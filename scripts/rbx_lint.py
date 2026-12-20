#!/usr/bin/env python3
"""rbx_lint.py - fast static checks for Roblox Luau code (security, performance,
deprecated APIs, DataStore safety, AI slop). Python 3.8+, no packages.

Findings are leads, not verdicts: Claude confirms each one in the code before
calling it a bug. Strings and comments are masked before matching, so rules do
not fire on text inside them.

Usage:
  rbx_lint.py [paths...]            scan files/folders (default: .)
  rbx_lint.py --diff                only files changed vs git HEAD (+ untracked)
  rbx_lint.py --min medium          hide findings below a severity
  rbx_lint.py --only S,P            only rule groups (S,P,D,DS,Q) or ids (RBX-S001)
  rbx_lint.py --json                machine-readable output
  rbx_lint.py --list-rules          print the rule table (markdown)
  rbx_lint.py --hook                PostToolUse hook mode (reads hook JSON on stdin)

Suppress a finding:  -- rbx-lint: ignore RBX-S001   (same line or the line above)
Suppress a file:     -- rbx-lint: ignore-file
Project config:      .rbxlint.json in the project root (or --config PATH):
  { "disable": ["RBX-Q007", "D"], "severity": {"RBX-DS002": "low"},
    "exclude": ["**/vendor/**", "src/legacy/**"] }
Hook mode also checks the file against the Roblox API dump when one is cached (run
`rbx_api.py version` once to download it), reporting APIs that do not exist.
Hook mode only reports lines changed vs git HEAD (whole file when it is new or git is
missing), so old code in a legacy file does not nag on every edit.
Exit code: 1 when any 'high' finding is reported, else 0 (hook mode: 2 = show to Claude).
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _luau import (mask, mask_both, context_of, iter_files, read, git_changed, block_after, changed_lines,  # noqa: E402
                   is_test_file, server_handlers, placement)

SEV_ORDER = {"info": 0, "low": 1, "medium": 2, "high": 3}
RULES = []


def rule(rid, sev, title, fix, contexts=None):
    def deco(fn):
        RULES.append({"id": rid, "sev": sev, "title": title, "fix": fix,
                      "contexts": contexts, "fn": fn})
        return fn
    return deco


def line_rule(rid, sev, title, fix, pattern, contexts=None, flags=0, strings=False):
    rx = re.compile(pattern, flags)

    def fn(f):
        for i, ln in enumerate(f.strs if strings else f.lines, 1):
            if rx.search(ln):
                yield i, None
    rule(rid, sev, title, fix, contexts)(fn)


def window(lines, i, after):
    return "\n".join(lines[i - 1:i - 1 + after])


class F:
    def __init__(self, path, src):
        self.path = path
        self.src = src
        self.code, strs, self.comments = mask_both(src)
        self.lines = self.code.split("\n")
        self.raw = src.split("\n")
        self.strs = strs.split("\n")  # comments blanked, strings kept
        self._handlers = None
        self._sims = None
        self.ctx = context_of(path)

    def handlers(self):
        """Server remote handlers, computed once per file (several rules use them)."""
        if self._handlers is None:
            self._handlers = list(server_handlers(self.lines)) if "OnServer" in self.code else []
        return self._handlers

    def sims(self):
        if self._sims is None:
            self._sims = [(i, block_after(self.lines, i, 80)) for i, ln in enumerate(self.lines, 1)
                          if "BindToSimulation" in ln and re.search(r"BindToSimulation\s*\(", ln)] \
                if "BindToSimulation" in self.code else []
        return self._sims


BARE = r"(?<![\w.:])"

# ---------------------------------------------------------------- security (S)
line_rule("RBX-S001", "high", "loadstring() runs arbitrary code; common in backdoors",
          "Remove it. If you need data, use a ModuleScript or JSON via HttpService:JSONDecode.",
          BARE + r"loadstring\s*\(")
line_rule("RBX-S002", "high", "require() by numeric asset id loads remote code (classic backdoor)",
          "Vendor the module into the project (Wally/pesde or a copied ModuleScript) and require it by path.",
          BARE + r"require\s*\(\s*\d{5,}")
line_rule("RBX-S003", "high", "getfenv/setfenv: used by obfuscated backdoors and disables Luau optimizations",
          "Remove; pass dependencies explicitly.",
          BARE + r"[gs]etfenv\s*\(")


VALIDATION = re.compile(r"\btypeof\s*\(|\btype\s*\(|\bt\.(strict|string|number|integer|boolean|table|instance|Instance|"
                        r"interface|union|optional|array|map|tuple|Vector3|CFrame|literal|keyOf|valueOf)\w*|"
                        r"\b(validate|check|guard|assert|sanitize|verify)\w*\s*[.(]|\bGuard\.\w+|\bisfinite\b|:IsA\s*\(", re.I)


def client_params(h):
    """Parameter names a client controls (everything after the player argument)."""
    p = h["params"] or []
    if p[:1] == ["self"]:
        p = p[1:]
    return p[1:]


@rule("RBX-S004", "high", "Server remote handler without argument checks",
      "Validate every client argument with typeof()/type() + range/NaN checks before use (see rbx-security). A type annotation is not a check.")
def s004(f):
    for h in f.handlers():
        if h["params"] is None:
            continue
        cp = client_params(h)
        if not cp or cp == ["..."]:
            continue  # only player, or a generic forwarder (middleware) - check where args end up
        body = "\n".join(l for _, l in h["body"])
        if not VALIDATION.search(body):
            where = " (handler %s, defined at line %d)" % (h["named"], h["def_line"]) if h["named"] else ""
            yield h["line"], "params: " + ", ".join(cp) + where


@rule("RBX-S005", "medium", "Server handler takes a client-supplied economy/combat value",
      "Never accept price, damage, currency or reward amounts from the client. Look them up or compute them on the server.")
def s005(f):
    bad = re.compile(r"^(price|cost|amount|damage|dmg|cash|coins?|money|gold|gems?|xp|exp|reward|points|health|hp|speed|value|multiplier)$", re.I)
    for h in f.handlers():
        if h["params"]:
            hits = [p for p in client_params(h) if bad.match(p)]
            if hits:
                yield h["line"], "client sends: " + ", ".join(hits)


line_rule("RBX-S006", "high", "Server calls InvokeClient: a client can yield the server thread forever or error it",
          "Use RemoteEvents server->client. If you must, wrap in task.spawn + timeout and never trust the result.",
          r":\s*InvokeClient\s*\(")


@rule("RBX-S007", "high", "Hard-coded secret or webhook URL",
      "Move it to the Secrets Store (HttpService:GetSecret) and rotate the leaked value.")
def s007(f):
    rx = re.compile(r"(discord(app)?\.com/api/webhooks/|api[_-]?key\s*=\s*[\"'][A-Za-z0-9_\-]{12,}|bearer\s+[A-Za-z0-9_\-.]{20,}|sk-[A-Za-z0-9]{20,})", re.I)
    for i, ln in enumerate(f.raw, 1):
        if rx.search(ln):
            yield i, None


@rule("RBX-S008", "high", "ProcessReceipt never returns NotProcessedYet (purchases can be lost or granted unsaved)",
      "Return Enum.ProductPurchaseDecision.NotProcessedYet on every failure path; grant + save before PurchaseGranted.")
def s008(f):
    if re.search(r"\.ProcessReceipt\s*=", f.code) and "NotProcessedYet" not in f.code:
        for i, ln in enumerate(f.lines, 1):
            if re.search(r"\.ProcessReceipt\s*=", ln):
                yield i, None


line_rule("RBX-S009", "medium", "Granting from PromptGamePassPurchaseFinished alone",
          "Treat the event as a hint; confirm with MarketplaceService:UserOwnsGamePassAsync on the server.",
          r"PromptGamePassPurchaseFinished")


@rule("RBX-S010", "high", "Client script references server-only storage (won't replicate; suggests client-authority design)",
      "Move shared code to ReplicatedStorage; keep server logic on the server.", contexts=("client", "client-module"))
def s010(f):
    for i, ln in enumerate(f.strs, 1):
        if re.search(r"(ServerStorage|ServerScriptService)", ln):
            yield i, None


@rule("RBX-S011", "medium", "Client changes leaderstats/currency values directly",
      "Values set on the client never replicate. Ask the server via a validated remote.", contexts=("client", "client-module"))
def s011(f):
    for i, ln in enumerate(f.lines, 1):
        if re.search(r"leaderstats.*\.Value\s*[+\-]?=(?!=)", ln):
            yield i, None


@rule("RBX-S012", "medium", "User-entered text shown to others without TextService filtering",
      "Non-chat text (signs, pet names): TextService:FilterStringAsync + GetNonChatStringForBroadcastAsync on the server. Player-to-player chat must go through TextChatService instead.")
def s012(f):
    if f.ctx not in ("server", "server-module"):
        return
    if re.search(r"OnServerEvent", f.code) and re.search(r"\.(Text|Name)\s*=\s*\w+", f.code) \
            and "FilterStringAsync" not in f.code:
        for i, ln in enumerate(f.lines, 1):
            if re.search(r"\.(Text)\s*=\s*(msg|message|text|name|title|input|str)\b", ln, re.I):
                yield i, None


line_rule("RBX-S013", "low", "HttpService request built from string concatenation",
          "Check that no player-controlled value reaches the URL; URL-encode with HttpService:UrlEncode.",
          r":\s*(GetAsync|PostAsync|RequestAsync)\s*\([^)]*\.\.", contexts=("server", "server-module", "module"))

@rule("RBX-S014", "high", "Player-written text relayed to other clients through a remote (custom chat)",
      "Player-to-player text must go through TextChatService (age-based chat, filtering, reporting). Use TextChannel/TextChatCommand or system messages; keep remotes for non-chat data.")
def s014(f):
    text = re.compile(r"^(msg|message|text|chat\w*|content|said|whisper\w*)$", re.I)
    for h in f.handlers():
        hits = [p for p in client_params(h) if text.match(p)] if h["params"] else []
        if not hits:
            continue
        for j, l2 in h["body"]:
            if re.search(r":\s*(FireAllClients|FireClient)\s*\(", l2) and any(re.search(r"\b%s\b" % re.escape(x), l2) for x in hits):
                yield j, "relays: " + ", ".join(hits)
                break


@rule("RBX-S015", "high", "Server handler takes the acting player's identity from the client",
      "Use the `player` argument Roblox passes first; it cannot be spoofed. Accept a userId only as a *target*, and then check the sender may act on it.")
def s015(f):
    ident = re.compile(r"^(userid|user_id|playerid|player_id|playername|username|plr|sender|senderid|fromplayer|who)$", re.I)
    for h in f.handlers():
        hits = [p for p in client_params(h) if ident.match(p)] if h["params"] else []
        if hits:
            yield h["line"], "client sends: " + ", ".join(hits)


line_rule("RBX-S016", "low", "SetNetworkOwner(player): that client now controls this part's physics",
          "Fine for the player's own vehicle/projectile if you validate the results; never for objects that decide outcomes. Consider Server Authority for competitive physics.",
          r":\s*SetNetworkOwner\s*\(\s*[A-Za-z_]", contexts=("server", "server-module"))


@rule("RBX-S017", "medium", "TeleportService call inside a remote handler with a client-supplied place or server id",
      "Look the destination up on the server (allow-list of place ids); never teleport to an id the client sent.")
def s017(f):
    dest = re.compile(r"^(placeid|place_id|place|jobid|job_id|serverid|accesscode|code|destination)$", re.I)
    for h in f.handlers():
        hits = [p for p in client_params(h) if dest.match(p)] if h["params"] else []
        if hits:
            for j, l2 in h["body"]:
                if re.search(r"Teleport\w*\s*\(", l2):
                    yield j, "client sends: " + ", ".join(hits)
                    break


@rule("RBX-S018", "info", "Remote handler is a function this file does not define (could not be checked)",
      "Open the handler where it is defined and check its arguments by hand.")
def s018(f):
    for h in f.handlers():
        if h["named"] and h["params"] is None:
            yield h["line"], h["named"]


# ------------------------------------------------------------- performance (P)


@rule("RBX-P001", "high", "while-true loop without a yield (freezes the script / server)",
      "Add task.wait() or, better, drive it by an event or RunService.Heartbeat.")
def p001(f):
    for i, ln in enumerate(f.lines, 1):
        if re.search(r"^\s*while\s+true\s+do\b", ln):
            body = window(f.lines, i + 1, 40)
            depth, seg = 1, []
            for b in body.split("\n"):
                depth += len(re.findall(r"\b(do|then|function)\b", b)) - len(re.findall(r"\bend\b", b))
                depth -= len(re.findall(r"\belseif\b", b))  # elseif adds 'then' without new block
                seg.append(b)
                if depth <= 0:
                    break
            s = "\n".join(seg)
            if not re.search(r"(task\.wait|\bwait|:Wait|WaitForChild|Async|coroutine\.yield|task\.desynchronize|\bbreak\b|\breturn\b)", s):
                yield i, None


line_rule("RBX-P002", "medium", "`while wait() do` loop (polling)",
          "Replace polling with events (Changed/GetPropertyChangedSignal/CollectionService) or Heartbeat with dt.",
          r"^\s*while\s+(task\.)?wait\s*\(")


@rule("RBX-P003", "medium", "Expensive call inside a per-frame callback",
      "Cache instances/services outside the callback; use CollectionService or a maintained list; pool instances.")
def p003(f):
    start = re.compile(r"(RenderStepped|Heartbeat|Stepped|PreSimulation|PostSimulation|PreRender|BindToRenderStep)\b")
    heavy = re.compile(r"(:GetDescendants\(|:GetChildren\(|Instance\.new\(|:GetService\(|:FindFirstChild\w*\(|:WaitForChild\(|:Clone\(\)|:Create\(|RaycastParams\.new\(|OverlapParams\.new\(|:GetPlayers\(\)|:GetTagged\()")
    for i, ln in enumerate(f.lines, 1):
        if start.search(ln) and ("Connect" in ln or "BindToRenderStep" in ln):
            for j in range(i + 1, min(i + 30, len(f.lines) + 1)):
                l2 = f.lines[j - 1]
                if re.match(r"^\S", l2) and l2.strip().startswith("end"):
                    break
                m = heavy.search(l2)
                if m:
                    yield j, m.group(1).strip("(")
                    break


@rule("RBX-P004", "high", "RenderStepped/BindToRenderStep used in a server script", "These only run on the client. Use RunService.Heartbeat on the server.",
      contexts=("server", "server-module"))
def p004(f):
    for i, ln in enumerate(f.lines, 1):
        if re.search(r"RenderStepped|BindToRenderStep|PreRender", ln):
            yield i, None


@rule("RBX-P005", "low", ":Connect inside a loop (possible connection leak)",
      "Store the connection and Disconnect it, or use a Trove/Maid/Janitor tied to the object's lifetime.")
def p005(f):
    loop = re.compile(r"^\s*(for|while)\b.*\bdo\s*$")
    for i, ln in enumerate(f.lines, 1):
        if loop.search(ln):
            for j in range(i + 1, min(i + 12, len(f.lines) + 1)):
                l2 = f.lines[j - 1]
                if re.search(r"^\s*local\s+\w+\s*=.*:Connect\(|\w+\s*\[\s*.+\]\s*=.*:Connect\(|table\.insert\(.*:Connect\(|:Add\(|:Connect\(", l2):
                    if re.search(r":Connect\(", l2) and not re.search(r"=\s*.*:Connect\(|table\.insert|:Add\(|:Once\(", l2):
                        yield j, None
                    break


@rule("RBX-P006", "low", "Touched handler without a debounce",
      "Add a per-player/per-part debounce (table keyed by player with os.clock()), or use spatial queries.")
def p006(f):
    for i, ln in enumerate(f.lines, 1):
        if re.search(r"\.Touched\s*:\s*Connect", ln):
            body = window(f.lines, i, 15)
            if not re.search(r"(debounce|cooldown|lastTouch|os\.clock|tick\(|touching\[|db\b|busy)", body, re.I):
                yield i, None


line_rule("RBX-P007", "medium", "Instance.new with a parent argument (sets Parent before properties)",
          "Create, set properties, then set .Parent last (replication + change-event cost).",
          r"Instance\.new\s*\(\s*\"[^\"]*\"\s*,\s*[^)]", strings=True)
line_rule("RBX-P008", "low", ":GetDescendants() on workspace/game (full tree walk)",
          "Tag the instances you care about and use CollectionService:GetTagged / GetInstanceAddedSignal.",
          r"(workspace|game|Workspace)\s*:\s*GetDescendants\s*\(")
line_rule("RBX-P009", "low", "FireAllClients inside a per-frame callback or tight loop",
          "Batch updates, send deltas, rate-limit, or use UnreliableRemoteEvent for cosmetic high-frequency data.",
          r"(Heartbeat|RenderStepped|Stepped).*FireAllClients")

@rule("RBX-P010", "low", "while-true loop that only yields with task.wait() (runs every frame forever)",
      "Wait on an event, or use a real interval (task.wait(n)); per-frame work belongs in one Heartbeat connection.",
      contexts=("server", "server-module", "module"))
def p010(f):
    for i, ln in enumerate(f.lines, 1):
        if re.search(r"^\s*while\s+true\s+do\b", ln):
            body = block_after(f.lines, i, 40)
            waits = [l for _, l in body if re.search(r"\btask\.wait\s*\(", l)]
            if waits and all(re.search(r"\btask\.wait\s*\(\s*\)", l) for l in waits) \
                    and not any(re.search(r":Wait\s*\(|Async\s*\(|WaitForChild", l) for _, l in body):
                yield i, None


@rule("RBX-P011", "medium", "Per-player loop inside a per-frame callback that fires a remote to each player",
      "Send one batched FireAllClients (or per-player deltas at 10-20 Hz), not a remote per player per frame.")
def p011(f):
    start = re.compile(r"(RenderStepped|Heartbeat|Stepped|PreSimulation|PostSimulation)\b.*Connect")
    for i, ln in enumerate(f.lines, 1):
        if start.search(ln):
            body = block_after(f.lines, i, 40)
            loop = any(re.search(r"\bfor\b.*GetPlayers\s*\(", l) for _, l in body)
            for j, l2 in body:
                if loop and re.search(r":\s*FireClient\s*\(", l2):
                    yield j, None
                    break


# ---------------------------------------------------------------- datastore (DS)


OPEN = re.compile(r"\b(function|do|then|repeat)\b")
CLOSE = re.compile(r"\b(end|until)\b")


def _net(line):
    return len(OPEN.findall(line)) - len(re.findall(r"\belseif\b", line)) - len(CLOSE.findall(line))


def protected(f, i):
    """True if line i sits inside an open pcall/xpcall/Promise block, or inside a named
    function that the file calls through pcall/xpcall/retry."""
    depth = 0
    for j in range(i - 1, max(0, i - 250), -1):
        ln = f.lines[j - 1]
        depth += _net(ln)
        if depth > 0:
            if re.search(r"\b(x?pcall|Promise\.\w+|retry\w*|withRetry)\s*\(", ln):
                return True
            m = re.search(r"function\s+([\w.:]+)\s*\(|local\s+(\w+)\s*=\s*function\s*\(", ln)
            if m:
                name = (m.group(1) or m.group(2)).replace(":", ".").split(".")[-1]
                if re.search(r"\b(x?pcall|retry\w*)\s*\(\s*[\w.:]*\b" + re.escape(name) + r"\b", f.code):
                    return True
                depth -= 1  # keep walking outward past this function
    return False


@rule("RBX-DS001", "high", "DataStore call not wrapped in pcall",
      "Wrap every DataStore/MemoryStore call in pcall with retry + backoff; handle failure explicitly.")
def ds001(f):
    if "Async" not in f.code:
        return
    rx = re.compile(r"([\w.\]\)]+)\s*:\s*(GetAsync|SetAsync|UpdateAsync|IncrementAsync|RemoveAsync|GetSortedAsync|ListKeysAsync)\s*\(")
    for i, ln in enumerate(f.lines, 1):
        m = rx.search(ln)
        if not m or re.search(r"Http", m.group(1)) or m.group(1) == "self" or re.match(r"^\s*(local\s+)?function\b", ln):
            continue
        if "pcall" in ln or not protected(f, i):
            if "pcall" not in ln:
                yield i, None


line_rule("RBX-DS002", "medium", "SetAsync on player data (last write wins, can overwrite newer data)",
          "Use UpdateAsync with a session lock / version check, or a proven library (ProfileStore).",
          r":\s*SetAsync\s*\(")


@rule("RBX-DS003", "high", "Saves on PlayerRemoving but no game:BindToClose (data lost on shutdown)",
      "Add game:BindToClose that saves all remaining players in parallel and waits for completion.")
def ds003(f):
    if "PlayerRemoving" in f.code and re.search(r"(SetAsync|UpdateAsync)", f.code) and "BindToClose" not in f.code:
        for i, ln in enumerate(f.lines, 1):
            if "PlayerRemoving" in ln:
                yield i, None
                return


line_rule("RBX-DS004", "medium", "DataStore key built from player Name (names change)",
          "Key by player.UserId.", r":\s*(GetAsync|SetAsync|UpdateAsync|RemoveAsync)\s*\([^)]*\b(player|plr|Player|client|user|target)\w*\.(Name|DisplayName)\b")

@rule("RBX-DS005", "medium", "DataStore write inside a Changed handler (saves on every value change)",
      "Keep changes in a session table and save on leave, on an interval and in BindToClose. Writes count against the experience-wide budget.")
def ds005(f):
    for i, ln in enumerate(f.lines, 1):
        if re.search(r"(\.Changed|GetPropertyChangedSignal\s*\([^)]*\)|GetAttributeChangedSignal\s*\([^)]*\))\s*:\s*Connect", ln):
            for j, l2 in block_after(f.lines, i, 25):
                if re.search(r":\s*(SetAsync|UpdateAsync|IncrementAsync)\s*\(", l2):
                    yield j, None
                    break


@rule("RBX-DS006", "medium", "DataStore write inside a loop without a yield between calls",
      "Space writes out (task.wait / budget check) or batch into one key; bursts hit KeyThrottled / ExperienceThrottled errors.")
def ds006(f):
    for i, ln in enumerate(f.lines, 1):
        if re.search(r"^\s*for\b.*\bdo\s*$", ln):
            body = block_after(f.lines, i, 30)
            w = [j for j, l in body if re.search(r":\s*(SetAsync|UpdateAsync|RemoveAsync)\s*\(", l)]
            if w and not any(re.search(r"task\.(wait|spawn|defer)|GetRequestBudgetForRequestType", l) for _, l in body):
                yield w[0], None


# ------------------------------------------------------- deprecated / modern (D)
line_rule("RBX-D001", "low", "Global wait() (throttled, deprecated)", "task.wait()", BARE + r"wait\s*\(")
line_rule("RBX-D002", "low", "Global spawn() (deprecated)", "task.spawn() or task.defer()", BARE + r"spawn\s*\(")
line_rule("RBX-D003", "low", "Global delay() (deprecated)", "task.delay()", BARE + r"delay\s*\(")
line_rule("RBX-D004", "low", "Lower-case :connect / :disconnect / :wait", ":Connect / :Disconnect / :Wait", r":(connect|disconnect)\s*\(")
line_rule("RBX-D005", "low", ":Remove() is deprecated", ":Destroy() (or Parent = nil if you reuse it)", r":Remove\s*\(\s*\)")
line_rule("RBX-D006", "info", "tick() is deprecated", "os.clock() for durations, os.time()/DateTime for wall time", BARE + r"tick\s*\(\s*\)")
line_rule("RBX-D007", "medium", "Legacy BodyMover (BodyVelocity/BodyGyro/...)",
          "Use constraints: LinearVelocity, AngularVelocity, AlignPosition, AlignOrientation, VectorForce.",
          r"\"(BodyVelocity|BodyGyro|BodyPosition|BodyForce|BodyAngularVelocity|BodyThrust|RocketPropulsion)\"", strings=True)
line_rule("RBX-D008", "low", "Humanoid:LoadAnimation is deprecated", "humanoid:FindFirstChildOfClass(\"Animator\"):LoadAnimation(anim)",
          r"[Hh]umanoid\s*:\s*LoadAnimation\s*\(")
line_rule("RBX-D009", "low", "Global unpack / table.getn", "table.unpack / #t", BARE + r"unpack\s*\(|table\.getn\s*\(")
line_rule("RBX-D010", "info", "game.Workspace / game:GetService(\"Workspace\")", "use the `workspace` global",
          r"game\s*\.\s*Workspace\b")
line_rule("RBX-D011", "low", "repeat-wait polling loop", "Wait on the event that changes the condition (signal:Wait() or a Changed event)",
          r"^\s*repeat\s+(task\.)?wait\s*\(")

line_rule("RBX-D012", "low", "SetPrimaryPartCFrame / GetPrimaryPartCFrame are deprecated", "Model:PivotTo(cf) / Model:GetPivot()",
          r":\s*(SetPrimaryPartCFrame|GetPrimaryPartCFrame)\s*\(")
@rule("RBX-D013", "medium", "Legacy chat API (Chat service / ChatService speakers and command functions)",
      "TextChatService: TextChannel.MessageReceived, TextChatCommand for commands, OnIncomingMessage for styling.")
def d013(f):
    rx = re.compile(r"GetService\s*\(\s*\"Chat\"\s*\)|ChatService\s*:\s*(RegisterProcessCommandsFunction|GetSpeaker)|\bChatServiceRunner\b")
    for i, ln in enumerate(f.strs, 1):
        if rx.search(ln):
            yield i, None  # once per file is enough
            return
line_rule("RBX-D014", "info", "FilteringEnabled check (always true)", "Remove the check.", r"\bFilteringEnabled\b")
line_rule("RBX-D015", "low", "Player:GetMouse() ignores touch and gamepad", "Input Action System (InputAction/InputBinding) or UserInputService + a camera raycast.",
          r":\s*GetMouse\s*\(\s*\)")

# -------------------------------------------------- server authority simulation (A)
# Only applies inside functions bound with RunService:BindToSimulation.


def sim_bodies(f):
    return f.sims()


@rule("RBX-A001", "medium", "Unsynced clock inside BindToSimulation (tick/os.clock/os.time)",
      "Use time(): it is synchronized and rolls back during resimulation.")
def a001(f):
    for _, body in sim_bodies(f):
        for j, l in body:
            if re.search(BARE + r"(tick\s*\(\s*\)|os\.clock\s*\(\s*\)|os\.time\s*\(|workspace:GetServerTimeNow\s*\()", l):
                yield j, None


@rule("RBX-A002", "medium", "Destroy() or reparenting inside BindToSimulation",
      "Record the intent in an attribute during simulation and destroy/reparent on the server in PostSimulation.")
def a002(f):
    for _, body in sim_bodies(f):
        for j, l in body:
            if re.search(r":\s*Destroy\s*\(\s*\)|\.Parent\s*=(?!=)", l) and "Instance.new" not in l:
                yield j, None


@rule("RBX-A003", "medium", "Effects, remotes or legacy input inside BindToSimulation",
      "Simulation code re-runs on rollback. Play sounds/particles from RenderStepped reading simulation state; read input through InputAction; fire remotes outside the bound function.")
def a003(f):
    rx = re.compile(r":\s*(Play|Emit|FireServer|FireClient|FireAllClients)\s*\(|UserInputService|ContextActionService|math\.random\s*\(|Random\.new\s*\(")
    for _, body in sim_bodies(f):
        for j, l in body:
            m = rx.search(l)
            if m:
                yield j, m.group(0).strip(": (")


# ------------------------------------------------------------ quality / slop (Q)
SLOP_COMMENT = re.compile(
    r"^--+\s*(this (function|script|module|code)|function to|loop (through|over)|create (a|the) new|get the |check if |set the |"
    r"increment |return the |initiali[sz]e (the )?variables?|define (a|the) |import |main (function|logic)|helper function|"
    r"end of (function|script)|now we|first,? we|next,? we|finally,? we|here we)(?!.*auto-?generated)", re.I)
PLACEHOLDER = re.compile(r"(TODO:?\s*implement|add your (code|logic) here|rest of (the )?code|your code here|\.\.\.\s*existing code|placeholder)", re.I)
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\u2705\u274C\u2728]")


@rule("RBX-Q001", "low", "Comment restates the code (AI-slop pattern)",
      "Delete it, or replace it with the *why* (constraint, gotcha, link).")
def q001(f):
    for ln, text in f.comments.items():
        t = text.strip()
        if not t.startswith("--["):
            if SLOP_COMMENT.match(t):
                yield ln, t[:60]


@rule("RBX-Q002", "medium", "Placeholder / unfinished code",
      "Finish the implementation or remove the stub; never ship placeholders.")
def q002(f):
    for ln, text in f.comments.items():
        if PLACEHOLDER.search(text):
            yield ln, text.strip()[:60]


@rule("RBX-Q003", "low", "Emoji in code, comments or prints",
      "Remove; keep logs plain and greppable.")
def q003(f):
    for i, ln in enumerate(f.raw, 1):
        if EMOJI.search(ln):
            yield i, None


@rule("RBX-Q004", "low", "pcall result ignored (errors silently swallowed)",
      "If ignoring is intended (e.g. task.cancel), add a why-comment; otherwise: local ok, err = pcall(...) and handle it.")
def q004(f):
    for i, ln in enumerate(f.lines, 1):
        if re.match(r"^\s*pcall\s*\(", ln) and not f.comments.get(i) and not f.comments.get(i - 1):
            yield i, None


@rule("RBX-Q005", "low", "Chained FindFirstChild(...). (nil index if missing)",
      "Store the result and check it, or use WaitForChild with a timeout where waiting is intended.")
def q005(f):
    for i, ln in enumerate(f.lines, 1):
        if re.search(r":FindFirstChild\w*\s*\([^()]*\)\s*[.:]\s*[A-Za-z_]", ln) and not re.search(r"\b(if|and|or)\b[^=]*FindFirstChild", ln):
            yield i, None


@rule("RBX-Q006", "low", "Service fetched but never used", "Remove the unused local.")
def q006(f):
    for i, ln in enumerate(f.lines, 1):
        m = re.match(r"^\s*local\s+(\w+)\s*=\s*game\s*:\s*GetService\s*\(", ln)
        if m:
            name = m.group(1)
            if len(re.findall(r"\b" + re.escape(name) + r"\b", f.code)) == 1:
                yield i, name


@rule("RBX-Q007", "info", "ModuleScript without --!strict (or --!nonstrict) header",
      "Add --!strict to shared modules so the type solver catches mistakes.", contexts=("module", "server-module", "client-module"))
def q007(f):
    head = f.src.lstrip()[:200]
    if not re.match(r"--!(strict|nonstrict|nocheck)", head) and len(f.raw) > 15:
        yield 1, None


@rule("RBX-Q008", "low", "LocalPlayer used in a server script", "There is no LocalPlayer on the server; use the player argument.",
      contexts=("server",))
def q008(f):
    for i, ln in enumerate(f.lines, 1):
        if "LocalPlayer" in ln:
            yield i, None


@rule("RBX-Q009", "info", "Many print() calls left in server code", "Remove debug prints or route them through a logger with levels.",
      contexts=("server", "server-module"))
def q009(f):
    hits = [i for i, ln in enumerate(f.lines, 1) if re.match(r"^\s*print\s*\(", ln)]
    if len(hits) >= 5:
        yield hits[0], "%d prints" % len(hits)


@rule("RBX-Q010", "low", "Same service fetched more than once in one file", "Fetch each service once at the top of the file.")
def q010(f):
    seen = {}
    for i, ln in enumerate(f.strs, 1):
        m = re.match(r"^\s*local\s+\w+\s*=\s*game\s*:\s*GetService\s*\(\s*\"(\w+)\"", ln)
        if m:
            if m.group(1) in seen:
                yield i, m.group(1)
            seen[m.group(1)] = i


@rule("RBX-Q011", "info", "Many `:: any` casts in a strict file (types switched off where they matter)",
      "Type the value properly, or use `unknown` and refine with typeof() at the boundary.")
def q011(f):
    if not re.match(r"\s*--!strict", f.src):
        return
    hits = [i for i, ln in enumerate(f.lines, 1) if re.search(r"::\s*any\b", ln)]
    if len(hits) >= 5:
        yield hits[0], "%d casts" % len(hits)


@rule("RBX-Q012", "low", "Empty error branch: `if not ok then end` / pcall failure not handled",
      "Log with the error value, retry, or return a failure the caller handles.")
def q012(f):
    if "if not " not in f.code:
        return
    for i, ln in enumerate(f.lines, 1):
        if re.search(r"\bif\s+not\s+(ok|success|succ|s)\s+then\s+end\b", ln):
            yield i, None
        elif re.search(r"^\s*if\s+not\s+(ok|success|succ)\s+then\s*$", ln) and i < len(f.lines) \
                and re.match(r"^\s*end\b", f.lines[i]):
            yield i, None


# ---------------------------------------------------------------- location (L): where a script runs
# The container decides whether a script runs once, twice or never, and the same file name means different
# things per workflow: X.client.luau is a Client Script in Studio Script Sync, a LocalScript in Rojo (unless
# "emitLegacyScripts": false). _luau.placement() reads Rojo projects from the project file and Script Sync
# folders from their names. Sources: create.roblox.com/docs/scripting/locations and /scripting/sync, Rojo
# 7.8.1 source (all checked 2026-12-20).
REPLICATED = ("ReplicatedStorage", "ReplicatedFirst", "StarterPlayerScripts", "StarterCharacterScripts",
              "StarterGui", "StarterPack")
_WHAT = {"server": "Server Script", "client": "Client Script", "legacy": "Legacy Script", "local": "LocalScript"}


def _placed(f):
    """(script kind, container, workflow); kind is None when the container is unknown."""
    kind, where, flow = placement(f.path)
    return (kind, where, flow) if where else (None, None, flow)


def _how(kind, flow):
    name = {"rojo": "Rojo", "sync": "Script Sync"}[flow]
    return "%s, %s" % (_WHAT.get(kind, kind), name)


@rule("RBX-L001", "high", "Client Script in a Starter container runs twice (the original and the copy)",
      "Make it a LocalScript (Script Sync: X.local.luau; Rojo: drop \"emitLegacyScripts\": false or add a "
      "legacyClientScript syncRule), or move the one Client Script to ReplicatedStorage, as Roblox recommends.")
def l001(f):
    kind, where, flow = _placed(f)
    if kind == "client" and where in ("StarterPlayerScripts", "StarterCharacterScripts"):
        yield 1, "%s in %s" % (_how(kind, flow), where)


@rule("RBX-L002", "medium", "Server Script in a container that replicates to clients (Roblox advises ServerScriptService)",
      "Move it to ServerScriptService. Modules with server logic must not sit next to it here either: "
      "ModuleScripts in ReplicatedStorage or a Starter container are sent to every client.")
def l002(f):
    kind, where, flow = _placed(f)
    if kind == "server" and where in REPLICATED:
        yield 1, "%s in %s" % (_how(kind, flow), where)


@rule("RBX-L003", "medium", "Script never runs in this container",
      "ServerStorage: scripts never run there, keep only ModuleScripts. A LocalScript runs in StarterPlayerScripts, "
      "StarterCharacterScripts, StarterGui, StarterPack or ReplicatedFirst; a Client Script in ReplicatedStorage; "
      "a Legacy Script (Rojo's default for X.server.luau) in ServerScriptService or Workspace.")
def l003(f):
    kind, where, flow = _placed(f)
    if kind in (None, "module", "plugin"):
        return
    never = (where == "ServerStorage"
             or (kind == "local" and where in ("ReplicatedStorage", "ServerScriptService"))
             or (kind == "client" and where == "ServerScriptService")
             or (kind == "legacy" and where in ("ReplicatedStorage", "ReplicatedFirst", "StarterPlayerScripts")))
    if never:
        yield 1, "%s in %s" % (_how(kind, flow), where)


# ---------------------------------------------------------------- engine
def suppressed(f, line, rid):
    for k in (line, line - 1):
        c = f.comments.get(k, "")
        if "rbx-lint:" in c and "ignore" in c and (rid in c or re.search(r"ignore\s*$", c)):
            return True
    return False


def load_config(path=None, start="."):
    """Read .rbxlint.json (searching upward from `start`) or an explicit path."""
    import fnmatch  # noqa: F401
    if path is None:
        d = os.path.abspath(start if os.path.isdir(start) else os.path.dirname(start) or ".")
        for _ in range(12):
            cand = os.path.join(d, ".rbxlint.json")
            if os.path.exists(cand):
                path = cand
                break
            if os.path.isdir(os.path.join(d, ".git")) or os.path.dirname(d) == d:
                break
            d = os.path.dirname(d)
    cfg = {"disable": [], "severity": {}, "exclude": [], "_root": os.getcwd()}
    if path and os.path.exists(path):
        try:
            data = json.loads(read(path))
            cfg["disable"] = [str(x).upper().replace("RBX-", "") for x in data.get("disable", [])]
            cfg["severity"] = {("RBX-" + str(k).upper().replace("RBX-", "")): v for k, v in data.get("severity", {}).items()
                               if v in SEV_ORDER}
            cfg["exclude"] = [str(x) for x in data.get("exclude", [])]
            cfg["_root"] = os.path.dirname(os.path.abspath(path))
        except (ValueError, OSError) as e:
            sys.stderr.write("rbx_lint: ignoring bad config %s (%s)\n" % (path, e))
    return cfg


def rule_selected(rid, names):
    """names: ['S', 'DS', 'S001', ...] (already upper-cased, without RBX-)."""
    short = rid[4:]
    for n in names:
        if short == n or (short.startswith(n) and short[len(n):].isdigit()):
            return True
    return False


def excluded(path, cfg):
    import fnmatch
    rel = os.path.relpath(os.path.abspath(path), cfg["_root"]).replace("\\", "/")
    return any(fnmatch.fnmatch(rel, g) or fnmatch.fnmatch("/" + rel, g) for g in cfg["exclude"])


TEST_SKIP = ("S", "DS", "P", "A")


def lint_file(path, only=None, cfg=None, include_tests=False):
    cfg = cfg or {"disable": [], "severity": {}, "exclude": [], "_root": os.getcwd()}
    test = (not include_tests) and is_test_file(path)
    if cfg["exclude"] and excluded(path, cfg):
        return []
    try:
        f = F(path, read(path))
    except OSError as e:
        return [{"file": path, "line": 0, "id": "RBX-IO", "sev": "info", "title": str(e), "fix": "", "detail": None}]
    if any("rbx-lint: ignore-file" in c for c in f.comments.values()):
        return []
    out = []
    for r in RULES:
        if only and not rule_selected(r["id"], only):
            continue
        if cfg["disable"] and rule_selected(r["id"], cfg["disable"]):
            continue
        if test and rule_selected(r["id"], TEST_SKIP):
            continue
        if r["contexts"] and f.ctx not in r["contexts"]:
            continue
        sev = cfg["severity"].get(r["id"], r["sev"])
        for line, detail in r["fn"](f):
            if not suppressed(f, line, r["id"]):
                out.append({"file": path, "line": line, "id": r["id"], "sev": sev,
                            "title": r["title"], "fix": r["fix"], "detail": detail})
    return out


def list_rules():
    print("| Rule | Severity | Problem | Fix |\n|---|---|---|---|")
    for r in RULES:
        ctx = " (%s only)" % "/".join(r["contexts"]) if r["contexts"] else ""
        print("| %s | %s | %s%s | %s |" % (r["id"], r["sev"], r["title"].replace("|", "\\|"), ctx, r["fix"].replace("|", "\\|")))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*", default=["."])
    ap.add_argument("--diff", action="store_true")
    ap.add_argument("--min", default="info", choices=list(SEV_ORDER))
    ap.add_argument("--only", default="")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--list-rules", action="store_true")
    ap.add_argument("--hook", action="store_true")
    ap.add_argument("--max", type=int, default=200, help="max findings printed (text mode)")
    ap.add_argument("--config", default=None, help="path to .rbxlint.json (default: search upward)")
    ap.add_argument("--include-tests", action="store_true",
                    help="also run security/data/performance rules on spec, story and mock files")
    ap.add_argument("--summary", action="store_true", help="print counts per rule instead of every finding")
    a = ap.parse_args(argv)

    if a.list_rules:
        list_rules()
        return 0
    only = [o.strip().upper().replace("RBX-", "") for o in a.only.split(",") if o.strip()]

    if a.hook:
        try:
            data = json.load(sys.stdin)
            path = (data.get("tool_input") or {}).get("file_path") or ""
        except Exception:
            return 0
        if not path.endswith((".luau", ".lua")) or not os.path.exists(path):
            return 0
        cfg = load_config(a.config, start=path)
        res = [x for x in lint_file(path, None, cfg) if SEV_ORDER[x["sev"]] >= SEV_ORDER["medium"]]
        try:  # invented APIs, checked against the cached API dump (never downloads from a hook)
            import rbx_api
            dump = rbx_api.load(offline=True)
            if dump:
                for x in dump.check_file(path):
                    if x["id"] != "API006":
                        hint = " Did you mean: %s?" % ", ".join(x["hint"]) if x["hint"] else ""
                        res.append({"file": path, "line": x["line"], "id": "RBX-" + x["id"], "sev": "high",
                                    "title": x["message"], "fix": "Use an API that exists." + hint, "detail": None})
        except Exception:
            pass
        touched = changed_lines(path)
        if touched is not None:
            # file-level findings (line 1) and findings on or next to edited lines only
            res = [x for x in res if any(abs(x["line"] - t) <= 2 for t in touched)]
        if not res:
            return 0
        sys.stderr.write("rbx_lint found %d issue(s) in %s - confirm and fix before moving on:\n" % (len(res), path))
        for x in res[:15]:
            sys.stderr.write("  L%d %s [%s] %s -> %s\n" % (x["line"], x["id"], x["sev"], x["title"], x["fix"]))
        return 2

    files = git_changed() if a.diff else list(iter_files(a.paths))
    if files is None:
        print("git not available; scanning all paths", file=sys.stderr)
        files = list(iter_files(a.paths))
    cfg = load_config(a.config, start=a.paths[0] if a.paths else ".")
    results = []
    for p in files:
        results += [x for x in lint_file(p, only, cfg, a.include_tests) if SEV_ORDER[x["sev"]] >= SEV_ORDER[a.min]]
    results.sort(key=lambda x: (-SEV_ORDER[x["sev"]], x["file"], x["line"]))

    if a.json:
        print(json.dumps({"files": len(files), "findings": results}, indent=1))
    else:
        counts = {s: sum(1 for x in results if x["sev"] == s) for s in SEV_ORDER}
        print("rbx_lint: %d files, %d findings (high %d, medium %d, low %d, info %d)" % (
            len(files), len(results), counts["high"], counts["medium"], counts["low"], counts["info"]))
        if a.summary:
            per = {}
            for x in results:
                k = (x["id"], x["sev"], x["title"])
                per[k] = per.get(k, 0) + 1
            for (rid, sev, title), n in sorted(per.items(), key=lambda kv: (-SEV_ORDER[kv[0][1]], -kv[1])):
                print("%5d  %s %-6s %s" % (n, rid, sev, title))
            return 1 if counts["high"] else 0
        for x in results[:a.max]:
            d = " (%s)" % x["detail"] if x["detail"] else ""
            print("%s:%d  %s %-6s %s%s\n    fix: %s" % (x["file"], x["line"], x["id"], x["sev"], x["title"], d, x["fix"]))
        if len(results) > a.max:
            print("... %d more (use --min or --only to narrow, or --json)" % (len(results) - a.max))
    return 1 if any(x["sev"] == "high" for x in results) else 0


if __name__ == "__main__":
    sys.exit(main())
