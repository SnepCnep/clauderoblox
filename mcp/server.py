#!/usr/bin/env python3
"""Roblox Dev Kit MCP server (stdio, JSON-RPC 2.0, Python 3.8+ standard library only).

Read-only analysis of Roblox (Luau) projects for any MCP client. It complements Roblox
Studio's own MCP server: Studio's server edits and playtests the open place; this one
analyses code on disk and knows the engine's API surface.

Designed to be cheap for the model:
  * 8 tools with short descriptions; one of them (rbx_api) asks to be loaded up front.
  * Compact text results: findings grouped per file, each rule's fix printed once,
    paging with offset/limit, and a hard size cap with advice on how to narrow.
  * Results are cached per file state, so repeated calls on an unchanged project are instant.
  * Long reference text is offered as resources and prompts, not pushed into tool results.

Protocol: serves both eras. Legacy clients open with `initialize` (2024-11-05 .. 2025-11-25).
Modern clients (2026-07-28) send per-request `_meta` and may call `server/discover`.

Safety: every tool is read-only. File tools only read inside the allowed roots: the
directory the server was started in, $CLAUDE_PROJECT_DIR and $RBX_DEVKIT_ROOTS
(os.pathsep separated). stdout carries protocol messages only; logs go to stderr.
"""
import hashlib
import io
import json
import os
import sys
import time
import traceback
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import rbx_lint  # noqa: E402  (light; the heavier modules are imported on first use)
from _luau import iter_files, git_changed  # noqa: E402

SERVER_INFO = {"name": "roblox-devkit", "version": "0.10.0"}
LEGACY = ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"]
MODERN = ["2026-07-28"]
K_VERSION = "io.modelcontextprotocol/protocolVersion"
K_SERVER = "io.modelcontextprotocol/serverInfo"
MAX_CHARS = 20000          # stay far below clients' save-to-file and warning thresholds
LIST_TTL_MS = 3600000

INSTRUCTIONS = (
    "Roblox / Luau code analysis (read-only). Use rbx_api to confirm that an engine API (class, method, property, "
    "event, Enum item, service) really exists before writing it, and rbx_check after writing or changing Luau files: "
    "it runs the linter (security of RemoteEvents, DataStore safety, performance, deprecated APIs, Server Authority, "
    "AI slop), the API check and the require-cycle check in one call. rbx_remotes maps the exploit attack surface; "
    "rbx_graph shows require cycles and client code requiring server modules; rbx_project gives an overview of an "
    "unknown project. Findings from lint, remotes and graph are leads: confirm them in the code before reporting. "
    "API results come from the real Roblox API dump and are facts. This server never edits files or the Studio place."
)


class ToolError(Exception):
    """An error the model should see and can act on."""


# ------------------------------------------------------------------ paths
CLI_ROOTS = []   # filled from --root; when set, the start directory is NOT trusted


def roots():
    if CLI_ROOTS:
        # A desktop app starts the server in an arbitrary directory (it can be "/" or the home folder),
        # so only the folders the user picked count.
        out = list(CLI_ROOTS)
    else:
        out = [os.getcwd()]
        if os.environ.get("CLAUDE_PROJECT_DIR"):
            out.append(os.environ["CLAUDE_PROJECT_DIR"])
    out += [p for p in os.environ.get("RBX_DEVKIT_ROOTS", "").split(os.pathsep) if p]
    return [os.path.realpath(p) for p in out]


def safe(path):
    if not isinstance(path, str) or not path:
        raise ToolError("A path must be a non-empty string.")
    base = roots()[0]
    real = os.path.realpath(path if os.path.isabs(path) else os.path.join(base, path))
    for r in roots():
        if real == r or real.startswith(r.rstrip(os.sep) + os.sep):
            if not os.path.exists(real):
                raise ToolError("Path not found: %s (paths are relative to %s)." % (path, base))
            return real
    raise ToolError("Path is outside the project (%s): %s. Use a path inside the project, or start the server "
                    "with RBX_DEVKIT_ROOTS including that folder." % (base, path))


def safe_paths(a):
    paths = a.get("paths") or ["."]
    if isinstance(paths, str):
        paths = [paths]
    if not isinstance(paths, list) or not all(isinstance(p, str) for p in paths):
        raise ToolError("paths must be a list of strings, for example [\"src/server\"].")
    return [safe(p) for p in paths]


def rel(path):
    try:
        r = os.path.relpath(path, roots()[0])
        return path if r.startswith("..") else r.replace("\\", "/")
    except ValueError:
        return path


# ------------------------------------------------------------------ caches
_FILE = {}    # path -> {"sig": (mtime_ns, size), "lint": [...], "api": [...]}
_TREE = {}    # (kind, signature) -> result
_API = {"obj": None, "stamp": None}


def file_entry(path):
    st = os.stat(path)
    sig = (st.st_mtime_ns, st.st_size)
    e = _FILE.get(path)
    if not e or e["sig"] != sig:
        e = {"sig": sig}
        _FILE[path] = e
        if len(_FILE) > 20000:
            _FILE.clear()
            _FILE[path] = e
    return e


def files_of(paths):
    return list(iter_files(paths))


def tree_sig(files):
    h = hashlib.sha1()
    for p in files:
        try:
            st = os.stat(p)
        except OSError:
            continue
        h.update(("%s|%d|%d;" % (p, st.st_mtime_ns, st.st_size)).encode())
    return h.hexdigest()


def cached_tree(kind, files, compute):
    key = (kind, tree_sig(files))
    if key not in _TREE:
        if len(_TREE) > 64:
            _TREE.clear()
        _TREE[key] = compute()
    return _TREE[key]


def api():
    """The API dump, parsed once per process and re-read only when the cache file changes."""
    import rbx_api
    path = os.environ.get("RBX_API_DUMP") or os.path.join(rbx_api.cache_dir(), "api-dump.json")
    stamp = None
    if os.path.exists(path):
        st = os.stat(path)
        fresh = bool(os.environ.get("RBX_API_DUMP")) or (time.time() - st.st_mtime) < rbx_api.MAX_AGE
        stamp = (path, st.st_mtime_ns, st.st_size) if fresh else None
    if _API["obj"] is not None and stamp is not None and stamp == _API["stamp"]:
        return _API["obj"]
    try:
        obj = rbx_api.load()
    except Exception as e:
        raise ToolError("The Roblox API dump is not available (%s). The other tools still work. To fix: allow network "
                        "access to clientsettings.roblox.com and setup.rbxcdn.com, or raw.githubusercontent.com, "
                        "once, or set RBX_API_DUMP to a local API-Dump.json." % e)
    if os.path.exists(path):
        st = os.stat(path)
        stamp = (path, st.st_mtime_ns, st.st_size)
    _API.update(obj=obj, stamp=stamp)
    return obj


def lint_all(path):
    """All findings for one file (every rule, tests included), cached per file state."""
    e = file_entry(path)
    if "lint" not in e:
        e["lint"] = rbx_lint.lint_file(path, None, None, include_tests=True)
    return e["lint"]


def api_all(path, dump):
    e = file_entry(path)
    key = "api:%s" % id(dump)
    if key not in e:
        e[key] = dump.check_file(path)
    return e[key]


# ------------------------------------------------------------------ output helpers
def clip(text, hint):
    if len(text) <= MAX_CHARS:
        return text
    cut = text.rfind("\n", 0, MAX_CHARS)
    return text[:cut if cut > 0 else MAX_CHARS] + "\n[output cut at %d characters. %s]" % (MAX_CHARS, hint)


def page(items, a, default=60, cap=200):
    try:
        offset = max(0, int(a.get("offset") or 0))
        limit = min(cap, max(1, int(a.get("limit") or default)))
    except (TypeError, ValueError):
        raise ToolError("offset and limit must be whole numbers.")
    return items[offset:offset + limit], offset, limit


def page_note(total, offset, shown):
    if offset + shown >= total:
        return ""
    return "Showing %d-%d of %d. Next page: offset=%d." % (offset + 1, offset + shown, total, offset + shown)


def short_id(rid):
    return rid.replace("RBX-", "")


def group_by_file(rows):
    """rows: [(file, line, text)] -> lines grouped under one file heading each."""
    out, last = [], None
    for f, line, text in rows:
        if f != last:
            out.append(rel(f))
            last = f
        out.append("  %d %s" % (line, text))
    return out


# ------------------------------------------------------------------ tools
def select_lint(paths, a, files=None):
    from _luau import is_test_file
    only = [o.strip().upper().replace("RBX-", "") for o in (a.get("only") or "").split(",") if o.strip()]
    minimum = a.get("min") or "medium"
    if minimum not in rbx_lint.SEV_ORDER:
        raise ToolError("min must be one of: info, low, medium, high.")
    cfg = rbx_lint.load_config(None, start=paths[0])
    files = files if files is not None else files_of(paths)
    res = []
    for p in files:
        if cfg["exclude"] and rbx_lint.excluded(p, cfg):
            continue
        test = is_test_file(p)
        for x in lint_all(p):
            short = short_id(x["id"])
            if only and not rbx_lint.rule_selected(x["id"], only):
                continue
            if cfg["disable"] and rbx_lint.rule_selected(x["id"], cfg["disable"]):
                continue
            if test and rbx_lint.rule_selected(x["id"], rbx_lint.TEST_SKIP):
                continue
            sev = cfg["severity"].get(x["id"], x["sev"])
            if rbx_lint.SEV_ORDER[sev] >= rbx_lint.SEV_ORDER[minimum]:
                res.append(dict(x, sev=sev, short=short))
    res.sort(key=lambda x: (-rbx_lint.SEV_ORDER[x["sev"]], x["file"], x["line"]))
    return res, len(files)


def render_findings(res, a, n_files, title="lint"):
    counts = {s: sum(1 for x in res if x["sev"] == s) for s in ("high", "medium", "low", "info")}
    head = "%s: %d findings in %d files (%s)" % (title, len(res), n_files,
                                                ", ".join("%s %d" % (s, c) for s, c in counts.items() if c) or "none")
    if not res:
        return head
    if a.get("summary"):
        per = {}
        for x in res:
            k = (x["short"], x["sev"], x["title"])
            per[k] = per.get(k, 0) + 1
        lines = [head]
        for (rid, sev, title_), n in sorted(per.items(), key=lambda kv: (-rbx_lint.SEV_ORDER[kv[0][1]], -kv[1])):
            lines.append("%5d  %s %s  %s" % (n, rid, sev, title_))
        lines.append("Details: call again without summary, with only=<rule or group> or paths=<folder>.")
        return "\n".join(lines)
    shown, offset, _ = page(res, a)
    rows = [(x["file"], x["line"], "%s %s%s" % (x["short"], x["sev"], " (%s)" % x["detail"] if x["detail"] else ""))
            for x in sorted(shown, key=lambda x: (x["file"], x["line"]))]
    lines = [head] + group_by_file(rows)
    rules = {}
    for x in shown:
        rules.setdefault(x["short"], (x["title"], x["fix"]))
    lines.append("Rules:")
    for rid in sorted(rules):
        lines.append("  %s %s%s" % (rid, rules[rid][0], ". Fix: " + rules[rid][1] if a.get("detail") else ""))
    if not a.get("detail"):
        lines.append("Fixes: detail=true, or rbx_lint explain=<rule>.")
    note = page_note(len(res), offset, len(shown))
    if note:
        lines.append(note)
    return "\n".join(lines)


def t_lint(a):
    if a.get("explain"):
        rid = str(a["explain"]).upper()
        rid = rid if rid.startswith("RBX-") else "RBX-" + rid
        for r in rbx_lint.RULES:
            if r["id"] == rid:
                return "%s (%s)%s\nProblem: %s\nFix: %s" % (r["id"], r["sev"], ", only in %s scripts" % "/".join(r["contexts"])
                                                            if r["contexts"] else "", r["title"], r["fix"])
        raise ToolError("Unknown rule %s. Rule ids look like S004 or RBX-S004; groups are S, DS, P, D, A, Q." % a["explain"])
    paths = safe_paths(a)
    res, n = select_lint(paths, a)
    return clip(render_findings(res, a, n), "Use summary=true, a higher min, only=<group>, or a narrower path.")


def api_lines(findings, a):
    shown, offset, _ = page(findings, a)
    rows = []
    for f in shown:
        hint = f["hint"] if isinstance(f["hint"], list) else ([f["hint"]] if f["hint"] else [])
        rows.append((f["file"], f["line"], "%s %s%s" % (f["id"], f["message"], " -> " + " / ".join(hint) if hint else "")))
    return group_by_file(rows), page_note(len(findings), offset, len(shown))


def t_check(a):
    """Lint + API existence + require graph, on given paths or on files changed in git."""
    if a.get("changed"):
        base = roots()[0]
        changed = git_changed(base)
        if changed is None:
            raise ToolError("changed=true needs a git repository at %s. Pass paths instead." % base)
        files = [os.path.realpath(p) for p in changed]
        scope = "changed files"
        paths = [base]
    else:
        paths = safe_paths(a)
        files = files_of(paths)
        scope = ", ".join(rel(p) for p in paths)
    if not files:
        return "check (%s): no Luau files to check." % scope
    out = []
    res, n = select_lint(paths, a, files)
    out.append(render_findings(res, a, n, "lint"))
    try:
        dump = api()
        found = [f for p in files for f in api_all(p, dump) if f["id"] != "API006" or a.get("min") in ("low", "info")]
        lines, note = api_lines(found, a)
        out.append("api: %d APIs that do not exist or cannot be used" % len(found) if found else "api: every checked API exists")
        out += lines + ([note] if note else [])
    except ToolError as e:
        out.append("api: skipped. %s" % e)
    import rbx_graph
    all_files = files_of([roots()[0]]) if a.get("changed") else files
    g = cached_tree("graph", all_files, lambda: graph_data(all_files))
    touched = {rel(p) for p in files}
    cyc = [c for c in g["cycles"] if touched & set(c)] if a.get("changed") else g["cycles"]
    wrong = [w for w in g["wrong_side"] if w[0] in touched] if a.get("changed") else g["wrong_side"]
    if cyc or wrong:
        out.append("structure: %d require cycle(s), %d client/shared file(s) requiring server modules" % (len(cyc), len(wrong)))
        out += ["  cycle: " + " -> ".join(c) for c in cyc[:10]]
        out += ["  %s requires server module %s" % (s, t) for s, t in wrong[:10]]
    else:
        out.append("structure: no require cycles or wrong-side requires")
    out.append("Lint and structure findings are leads: confirm in the code. API findings are facts from the API dump.")
    return clip("\n".join(out), "Use summary=true, a higher min, or narrower paths.")


def t_api(a):
    modes = [k for k in ("verify", "lookup", "search") if a.get(k)]
    if len(modes) != 1:
        raise ToolError("Pass exactly one of: verify (list of references such as \"Humanoid:MoveTo\", \"Enum.KeyCode.Space\"), "
                        "lookup (\"Humanoid\" or \"Humanoid.MoveTo\"), search (text).")
    d = api()
    if modes[0] == "verify":
        refs = a["verify"] if isinstance(a["verify"], list) else [a["verify"]]
        if not all(isinstance(r, str) for r in refs):
            raise ToolError("verify must be a list of strings such as [\"Humanoid:MoveTo\", \"Enum.KeyCode.Space\"].")
        lines = []
        for r in (d.verify(x) for x in refs[:100]):
            if not r["exists"]:
                dym = " Did you mean: %s?" % ", ".join(r["did_you_mean"]) if r.get("did_you_mean") else ""
                lines.append("MISSING     %s - %s.%s" % (r["ref"], r["reason"], dym))
            elif r.get("deprecated"):
                lines.append("DEPRECATED  %s%s" % (r["signature"], " - use %s" % r["use_instead"] if r.get("use_instead") else ""))
            elif r.get("warning"):
                lines.append("RESTRICTED  %s - %s" % (r.get("signature", r["ref"]), r["warning"]))
            else:
                lines.append("ok          %s" % r.get("signature", "%s (%s)" % (r["ref"], r.get("kind", ""))))
        return "\n".join(lines)
    if modes[0] == "lookup":
        ref = str(a["lookup"]).strip()
        cls, _, member = ref.replace(":", ".").partition(".")
        if member:
            m = d.describe_member(cls, member)
            if not m:
                r = d.verify(cls + ":" + member)
                return "MISSING %s - %s.%s" % (r["ref"], r["reason"], " Did you mean: %s?" % ", ".join(r["did_you_mean"])
                                              if r.get("did_you_mean") else "")
            return "%s\ndefined on %s; tags: %s; security: %s; thread safety: %s; simulation access: %s%s" % (
                m["signature"], m["defined_on"], ", ".join(m["tags"]) or "-", m["security"], m["thread_safety"],
                "yes" if m["simulation_access"] else "no",
                "\nDEPRECATED" + (" - use %s" % m["use_instead"] if m["use_instead"] else "") if m["deprecated"] else "")
        s = d.class_summary(cls)
        if not s:
            r = d.verify(cls)
            return "MISSING %s - %s.%s" % (cls, r["reason"], " Did you mean: %s?" % ", ".join(r["did_you_mean"])
                                          if r.get("did_you_mean") else "")
        lines = ["%s (inherits %s)%s%s" % (s["name"], " > ".join(s["inherits"]) or "nothing",
                                           " [%s]" % ", ".join(s["tags"]) if s["tags"] else "",
                                           "" if s["creatable"] else " not creatable with Instance.new")]
        for kind, names in s["members"].items():
            lines.append("%s: %s" % (kind, ", ".join(names)))
        lines.append("Inherited members are not listed. For one member's signature: lookup=\"%s.<member>\"." % s["name"])
        return clip("\n".join(lines), "Look up a single member instead.")
    q = str(a["search"])
    if len(q) < 2:
        raise ToolError("search needs at least 2 characters.")
    res = d.search(q, 40)
    return "\n".join("%s %s%s" % (r["kind"], r["name"], " [%s]" % ", ".join(r["tags"]) if r["tags"] else "") for r in res) \
        or "No class, member or enum contains \"%s\"." % q


def t_remotes(a):
    import rbx_remotes
    paths = safe_paths(a)
    files = files_of(paths)
    data = cached_tree("remotes:" + "|".join(paths), files, lambda: rbx_remotes.scan(paths))
    rows = []
    for name, r in data.items():
        def mark(v):
            return "-" if not v else "yes" if all(v) else "partial" if any(v) else "no"
        val, rate = mark(r["validated"]), mark(r["rate_limited"])
        risk = "-"
        if r["server_handler"]:
            risk = "high" if val in ("no", "partial") else "medium" if rate in ("no", "partial") else "low"
        elif r["client_fires"]:
            risk = "orphan"
        rows.append((risk, name, r, val, rate))
    order = {"high": 0, "medium": 1, "orphan": 2, "low": 3, "-": 4}
    rows.sort(key=lambda x: (order[x[0]], x[1]))
    want = a.get("risk")
    if want:
        if want not in order:
            raise ToolError("risk must be one of: high, medium, low, orphan.")
        rows = [r for r in rows if r[0] == want]
    if not rows:
        return "No remotes found%s." % (" with risk " + want if want else " (for a Studio-only project use Studio's script_grep for OnServerEvent)")
    counts = {}
    for r in rows:
        counts[r[0]] = counts.get(r[0], 0) + 1
    shown, offset, _ = page(rows, a)
    lines = ["remotes: %d (%s)" % (len(rows), ", ".join("%s %d" % (k, v) for k, v in sorted(counts.items(), key=lambda kv: order[kv[0]]))),
             "risk | remote | handlers | validated | rate-limited | client fire sites"]
    for risk, name, r, val, rate in shown:
        locs = ", ".join("%s:%s" % (rel(x.rpartition(":")[0]), x.rpartition(":")[2]) for x in r["server_handler"][:3]) or "-"
        lines.append("%s | %s | %s | %s | %s | %d" % (risk, name, locs, val, rate, len(r["client_fires"])))
    note = page_note(len(rows), offset, len(shown))
    lines.append(note or "high = a server handler takes client arguments and shows no checks. Read those handlers first; this is a heuristic.")
    return clip("\n".join(lines), "Use risk=high or a narrower path.")


def graph_data(files):
    import rbx_graph
    from _luau import context_of, is_test_file
    fs, edges, unresolved, dynamic = rbx_graph.build(files)
    comps = rbx_graph.cycles(fs, edges)
    ctx = {p: context_of(p) for p in fs}
    fan = {}
    for s, ts in edges.items():
        for t in ts:
            fan[t] = fan.get(t, 0) + 1
    return {
        "files": len(fs), "edges": sum(len(v) for v in edges.values()), "unresolved": len(unresolved), "dynamic": dynamic,
        "cycles": [[rel(x) for x in rbx_graph.cycle_path(c, edges)] for c in comps],
        "wrong_side": sorted((rel(s), rel(t)) for s, ts in edges.items() for t in ts
                             if ctx[s] in ("client", "client-module", "module") and ctx[t] in ("server", "server-module")
                             and not is_test_file(s)),
        "unused": sorted(rel(p) for p in fs if ctx[p] in ("module", "server-module", "client-module")
                         and not fan.get(p) and not is_test_file(p)),
        "top": sorted(((rel(p), n) for p, n in fan.items()), key=lambda x: -x[1])[:8],
    }


def t_graph(a):
    files = files_of(safe_paths(a))
    g = cached_tree("graph", files, lambda: graph_data(files))
    lines = ["require graph: %d scripts, %d requires resolved, %d unresolved, %d dynamic" % (g["files"], g["edges"], g["unresolved"], g["dynamic"]),
             "cycles (%d):" % len(g["cycles"])]
    lines += ["  " + " -> ".join(c) for c in g["cycles"][:15]] or ["  none"]
    lines.append("client or shared code requiring server-only modules (%d):" % len(g["wrong_side"]))
    lines += ["  %s requires %s" % w for w in g["wrong_side"][:20]] or ["  none"]
    unused, offset, _ = page(g["unused"], a, default=15)
    lines.append("modules nobody requires (%d; dead code or loaded dynamically):" % len(g["unused"]))
    lines += ["  " + u for u in unused] or ["  none"]
    note = page_note(len(g["unused"]), offset, len(unused))
    if note:
        lines.append("  " + note)
    lines.append("most required: " + ", ".join("%s (%d)" % t for t in g["top"]))
    lines.append("Resolved by name and path hints: confirm before acting.")
    return clip("\n".join(lines), "Use a narrower path.")


def t_project(a):
    import rbx_doctor
    import rbx_inventory
    root = safe(a.get("path") or ".")
    buf = io.StringIO()
    with redirect_stdout(buf):
        rbx_inventory.main(["--json", root])
    inv = json.loads(buf.getvalue())
    buf = io.StringIO()
    with redirect_stdout(buf):
        rbx_doctor.main(["--json", root])
    doc = json.loads(buf.getvalue())
    lines = ["project: %s%s" % (inv["kind"], " (%s)" % ", ".join(os.path.basename(p) for p in inv["projects"]) if inv["projects"] else ""),
             "scripts: %d (%s); --!strict in %d%%; server remote handlers: %d" % (
                 inv["scripts"], ", ".join("%s %d" % kv for kv in sorted(inv["by_context"].items())) or "none",
                 inv["strict_pct"], inv["server_remote_handlers"])]
    if inv.get("rojo_tree"):
        lines.append("rojo tree: " + "; ".join(inv["rojo_tree"][:12]))
    if inv["largest"]:
        lines.append("largest: " + ", ".join("%s (%d lines)" % (p, n) for n, p in inv["largest"][:5]))
    tools = ", ".join("%s %s" % (k, v) for k, v in doc["tools"].items() if v) or "none on PATH"
    lines.append("tools: " + tools)
    if doc["pinned"]:
        lines.append("pinned: " + ", ".join("%s=%s" % kv for kv in doc["pinned"].items()))
    lines.append("config files: " + (", ".join(k for k, v in doc["config"].items() if v) or "none"))
    lines.append("git: %s; CLAUDE.md: %s" % ("yes" if inv["has_git"] else "no", "yes" if inv["has_claude_md"] else "no"))
    lines += ["advice: " + x for x in doc["advice"]]
    return "\n".join(lines)


def t_modernize(a):
    import rbx_modernize
    report, auto, manual = [], 0, 0
    for p in files_of(safe_paths(a)):
        ap, mn = rbx_modernize.process(p, apply=False)
        if ap or mn:
            auto += len(ap)
            manual += len(mn)
            report.append((p, ap, mn))
    if not report:
        return "modernize preview: nothing to change."
    shown, offset, _ = page(report, a, default=25)
    lines = ["modernize preview: %d automatic fixes, %d manual items in %d files (nothing was changed)" % (auto, manual, len(report))]
    for p, ap, mn in shown:
        lines.append(rel(p))
        kinds = {}
        for x in ap:
            kinds.setdefault(x["change"].split(" (")[0], []).append(x["line"])
        lines += ["  auto %s at lines %s" % (k, ", ".join(map(str, sorted(v)[:12])) + (" ..." if len(v) > 12 else "")) for k, v in kinds.items()]
        lines += ["  manual %d: %s" % (x["line"], x["note"]) for x in mn[:12]]
    note = page_note(len(report), offset, len(shown))
    lines.append(note or "Apply the automatic fixes with scripts/rbx_modernize.py --apply (keeps .bak copies) once the user agrees.")
    return clip("\n".join(lines), "Use a narrower path.")


NOTES = os.path.join(ROOT, "skills", "rbx-write-code", "references", "platform-notes.md")


def note_sections():
    with open(NOTES, encoding="utf-8") as fh:
        text = fh.read()
    parts, cur, title = {}, [], "intro"
    for line in text.split("\n"):
        if line.startswith("## "):
            parts[title] = "\n".join(cur).strip()
            title, cur = line[3:].strip(), [line]
        else:
            cur.append(line)
    parts[title] = "\n".join(cur).strip()
    return parts


def t_notes(a):
    parts = note_sections()
    topic = (a.get("topic") or "").lower()
    titles = [t for t in parts if t != "intro"]
    if not topic:
        return "Recent Roblox platform changes (dated, with sources). Topics:\n" + "\n".join("  " + t for t in titles) + \
               "\nCall again with topic=<a word from a title>, for example topic=\"datastore\"."
    hits = [t for t in titles if topic in t.lower()] or [t for t in titles if topic in parts[t].lower()]
    if not hits:
        raise ToolError("No topic matches \"%s\". Topics: %s." % (topic, "; ".join(titles)))
    return clip("\n\n".join(parts[t] for t in hits[:3]), "Ask for a narrower topic.")


PATHS = {"type": "array", "items": {"type": "string"}, "description": "Files or folders. Default: whole project."}
PAGING = {"offset": {"type": "integer", "description": "Paging: skip this many."}, "limit": {"type": "integer"}}
LINT_OPTS = {"only": {"type": "string", "description": "Groups or rule ids: \"S,DS\", \"S004\". S security, DS DataStore, P performance, D deprecated, A Server Authority, Q quality."},
             "min": {"type": "string", "enum": ["info", "low", "medium", "high"], "description": "Default medium."},
             "summary": {"type": "boolean", "description": "Counts per rule only; use first on large projects."},
             "detail": {"type": "boolean", "description": "Include the fix for each rule."}}


def tool(name, title, desc, props, fn, required=(), always=False):
    t = {"name": name, "title": title, "description": desc, "fn": fn,
         "inputSchema": {"type": "object", "properties": props, "required": list(required), "additionalProperties": False},
         "annotations": {"readOnlyHint": True, "openWorldHint": name == "rbx_api"}}
    if always:
        t["_meta"] = {"anthropic/alwaysLoad": True}
    return t


TOOLS = [
    tool("rbx_api", "Check Roblox engine APIs",
         "Check Roblox engine APIs against the real API dump, to avoid invented or deprecated APIs. Pass exactly one of: "
         "verify (does it exist?), lookup (signature and tags of a member, or the members of a class), search (find by name).",
         {"verify": {"type": "array", "items": {"type": "string"},
                     "description": "References to check, e.g. [\"Humanoid:MoveTo\", \"Workspace.AuthorityMode\", \"Enum.KeyCode.Space\", \"TweenService\"]."},
          "lookup": {"type": "string", "description": "\"Humanoid\" for a class, \"Humanoid.MoveTo\" for one member."},
          "search": {"type": "string", "description": "Part of a class, member or enum name."}}, t_api, always=True),
    tool("rbx_check", "Check Luau files after writing or changing them",
         "One call after writing or changing Roblox Luau code: lint (remote security, DataStore safety, performance, "
         "deprecated APIs, Server Authority, AI slop), engine APIs that do not exist, and require cycles.",
         dict({"paths": PATHS, "changed": {"type": "boolean", "description": "Check only files changed in git (ignores paths)."}},
              **LINT_OPTS, **PAGING), t_check),
    tool("rbx_lint", "Lint Luau code",
         "Lint Roblox Luau code with filters and paging, or explain one rule. For a normal post-edit check prefer rbx_check.",
         dict({"paths": PATHS, "explain": {"type": "string", "description": "A rule id such as S014: returns its problem and fix."}},
              **LINT_OPTS, **PAGING), t_lint),
    tool("rbx_remotes", "Map RemoteEvents and their exploit risk",
         "List every RemoteEvent and RemoteFunction with its server handlers, whether they validate and rate-limit client "
         "arguments, and a risk level. Start of a security review.",
         dict({"paths": PATHS, "risk": {"type": "string", "enum": ["high", "medium", "low", "orphan"], "description": "Only this risk level."}},
              **PAGING), t_remotes),
    tool("rbx_graph", "Require graph: cycles and wrong-side requires",
         "Require cycles, client or shared code requiring server-only modules, modules nobody requires, most-required modules.",
         dict({"paths": PATHS}, **PAGING), t_graph),
    tool("rbx_project", "Project and toolchain overview",
         "Overview of an unknown Roblox project: type (Rojo, Script Sync, Studio-only), script counts, strict coverage, "
         "largest scripts, installed tools, missing config, setup advice.",
         {"path": {"type": "string", "description": "Project folder. Default: project root."}}, t_project),
    tool("rbx_modernize_preview", "Preview modernizing legacy Luau",
         "Dry run for old code: which deprecated calls (wait, spawn, :connect ...) can be rewritten automatically and which "
         "need a decision. Changes nothing.", dict({"paths": PATHS}, **PAGING), t_modernize),
    tool("rbx_notes", "Recent Roblox platform changes",
         "Dated notes with sources on recent platform changes: Server Authority, DataStore limits, TextChatService-only chat, "
         "Input Action System, remotes, Luau, Studio tooling, monetization policy. Without a topic it lists the topics.",
         {"topic": {"type": "string", "description": "A word such as \"datastore\", \"chat\" or \"authority\"."}}, t_notes),
]
BY_NAME = {t["name"]: t for t in TOOLS}

# ------------------------------------------------------------------ resources and prompts
REF = os.path.join(ROOT, "skills")
RESOURCES = [
    ("devkit://platform-notes", "Roblox platform notes", "Dated notes on recent platform changes, with sources.", NOTES),
    ("devkit://anti-slop", "Anti-AI-slop standard", "The checklist every output is held to.",
     os.path.join(REF, "rbx-write-code", "references", "anti-slop.md")),
    ("devkit://security-checklist", "Server handler security checklist", "What to verify for every remote handler.",
     os.path.join(REF, "rbx-security", "references", "checklist.md")),
    ("devkit://hardening-patterns", "Hardening patterns", "Validation helpers, rate limiting, intent-only remotes.",
     os.path.join(REF, "rbx-security", "references", "patterns.md")),
    ("devkit://performance-playbook", "Performance playbook", "Causes and fixes by area.",
     os.path.join(REF, "rbx-optimize", "references", "playbook.md")),
]
PROMPTS = {
    "security_audit": ("Audit this Roblox project for exploits",
                       [{"name": "path", "description": "Folder to audit (default: whole project)", "required": False}],
                       "Audit the Roblox project{where} for exploits. 1) Call rbx_remotes and read every handler with risk high, "
                       "then medium. 2) Call rbx_lint with only=\"S,DS\" and min=\"low\". 3) Read the resource "
                       "devkit://security-checklist and check each server handler against it. 4) Confirm every finding in the "
                       "code and drop false positives. Report per finding: severity, file:line, what an attacker sends and "
                       "gains, and the fix. End with what you did not check. Do not state that the game is secure."),
    "check_changes": ("Check the Luau files changed in git", [],
                      "Call rbx_check with changed=true. Confirm each lint or structure finding in the code, fix what is real, "
                      "and fix every API finding (those are facts). Then report what you fixed, what was a false positive and why, "
                      "and what you could not verify."),
    "modernize": ("Modernize legacy Luau code",
                  [{"name": "path", "description": "Folder to modernize", "required": False}],
                  "Modernize the legacy Roblox code{where} without changing behaviour. 1) Make sure there is a backup (git commit). "
                  "2) Call rbx_modernize_preview and show the user the summary. 3) After they agree, apply the automatic fixes with "
                  "scripts/rbx_modernize.py --apply, then work through the manual items system by system. 4) Never change DataStore "
                  "names, data shapes or remote names. 5) Call rbx_check on the result."),
    "release_check": ("Pre-release check for a Roblox game", [],
                      "Run a pre-release check. Call rbx_check with min=\"medium\" and summary=true, then rbx_remotes with risk=\"high\", "
                      "then rbx_graph. Treat high findings, high-risk remotes, require cycles and server modules required from the "
                      "client as blockers until confirmed false. Also check: one idempotent ProcessReceipt, BindToClose saving, chat "
                      "only through TextChatService, no debug remotes. Report Blockers, Should fix, Checked and fine, Not checked."),
}


def list_resources():
    return [{"uri": u, "name": n, "description": d, "mimeType": "text/markdown"} for u, n, d, _ in RESOURCES]


def read_resource(uri):
    for u, _, _, path in RESOURCES:
        if u == uri:
            with open(path, encoding="utf-8") as fh:
                return {"contents": [{"uri": u, "mimeType": "text/markdown", "text": fh.read()}]}
    return None


def get_prompt(name, args):
    if name not in PROMPTS:
        return None
    title, _, text = PROMPTS[name]
    path = (args or {}).get("path")
    text = text.replace("{where}", " under %s" % path if path else "")
    return {"description": title, "messages": [{"role": "user", "content": {"type": "text", "text": text}}]}


# ------------------------------------------------------------------ protocol
CAPS = {"tools": {"listChanged": False}, "resources": {"listChanged": False, "subscribe": False}, "prompts": {"listChanged": False}}


def send(msg):
    sys.stdout.write(json.dumps(msg, ensure_ascii=False, separators=(",", ":")) + "\n")
    sys.stdout.flush()


def call_tool(params):
    name, args = params.get("name"), params.get("arguments") or {}
    t = BY_NAME.get(name)

    def err(text):
        return {"content": [{"type": "text", "text": text}], "isError": True}
    if not t:
        return err("Unknown tool \"%s\". Tools: %s." % (name, ", ".join(BY_NAME)))
    if not isinstance(args, dict):
        return err("arguments must be an object.")
    props = t["inputSchema"]["properties"]
    unknown = sorted(set(args) - set(props))
    if unknown:
        return err("%s does not take %s. Arguments: %s." % (name, ", ".join(unknown), ", ".join(props) or "none"))
    try:
        return {"content": [{"type": "text", "text": t["fn"](args)}]}
    except ToolError as e:
        return err(str(e))
    except Exception as e:  # a bug in one tool must not take the server down
        sys.stderr.write(traceback.format_exc())
        return err("%s failed (%s: %s). This is a bug in the Dev Kit server; the other tools still work." % (name, type(e).__name__, e))


def handle(msg):
    method, mid = msg.get("method"), msg.get("id")
    params = msg.get("params") or {}
    if "id" not in msg:
        return  # notification: nothing to answer
    meta = params.get("_meta") if isinstance(params.get("_meta"), dict) else {}
    modern = K_VERSION in meta

    def ok(result, listing=False):
        if modern:
            result = dict(result, resultType="complete")
            result["_meta"] = dict(result.get("_meta") or {}, **{K_SERVER: SERVER_INFO})
            if listing:
                result.update(ttlMs=LIST_TTL_MS, cacheScope="public")
        send({"jsonrpc": "2.0", "id": mid, "result": result})

    def fail(code, message, data=None):
        e = {"code": code, "message": message}
        if data is not None:
            e["data"] = data
        send({"jsonrpc": "2.0", "id": mid, "error": e})
    if modern and meta[K_VERSION] not in MODERN:
        return fail(-32022, "Unsupported protocol version", {"supported": MODERN + LEGACY, "requested": meta[K_VERSION]})
    if method == "server/discover":
        return ok({"supportedVersions": MODERN + LEGACY, "capabilities": CAPS, "instructions": INSTRUCTIONS}, listing=True)
    if method == "initialize":
        want = params.get("protocolVersion")
        return ok({"protocolVersion": want if want in LEGACY else LEGACY[0], "capabilities": CAPS,
                   "serverInfo": SERVER_INFO, "instructions": INSTRUCTIONS})
    if method == "ping":
        return ok({})
    if method == "tools/list":
        return ok({"tools": [{k: v for k, v in t.items() if k != "fn"} for t in TOOLS]}, listing=True)
    if method == "tools/call":
        return ok(call_tool(params))
    if method == "resources/list":
        return ok({"resources": list_resources()}, listing=True)
    if method == "resources/templates/list":
        return ok({"resourceTemplates": []}, listing=True)
    if method == "resources/read":
        res = read_resource(params.get("uri"))
        return ok(res, listing=True) if res else fail(-32602, "Unknown resource: %s" % params.get("uri"))
    if method == "prompts/list":
        return ok({"prompts": [{"name": n, "title": p[0], "description": p[0], "arguments": p[1]} for n, p in PROMPTS.items()]}, listing=True)
    if method == "prompts/get":
        res = get_prompt(params.get("name"), params.get("arguments"))
        return ok(res) if res else fail(-32602, "Unknown prompt: %s" % params.get("name"))
    fail(-32601, "Method not found: %s" % method)


def parse_args(argv):
    """--root DIR [DIR ...] (repeatable). Unexpanded template values and empty strings are ignored."""
    out, take = [], False
    for a in argv:
        if a == "--root":
            take = True
        elif a.startswith("--"):
            take = False
        elif take and a and "${" not in a:
            out.append(a)
    return out


def main(argv=None):
    CLI_ROOTS[:] = parse_args(sys.argv[1:] if argv is None else argv)
    missing = [r for r in CLI_ROOTS if not os.path.isdir(r)]
    if missing:
        sys.stderr.write("roblox-devkit: project folder not found: %s\n" % ", ".join(missing))
    for raw in sys.stdin:
        raw = raw.strip()
        if not raw:
            continue
        try:
            msg = json.loads(raw)
        except ValueError:
            send({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}})
            continue
        for m in (msg if isinstance(msg, list) else [msg]):
            if not isinstance(m, dict):
                send({"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid request"}})
                continue
            try:
                handle(m)
            except Exception as e:
                sys.stderr.write(traceback.format_exc())
                if "id" in m:
                    send({"jsonrpc": "2.0", "id": m.get("id"), "error": {"code": -32603, "message": "Internal error: %s" % e}})
    return 0


if __name__ == "__main__":
    sys.exit(main())
