"""Shared helpers for the Roblox Dev Kit scripts. Python 3.8+, standard library only.

The main job here is `mask()`: it blanks out the contents of strings and comments
while keeping every line and column in place, so regex rules never fire on text
inside a string or a comment. Comments are returned separately for the rules
that look at comments (AI-slop comments, suppressions).
"""
import os
import re

LUAU_EXT = (".luau", ".lua")
SKIP_DIRS = {".git", "node_modules", "Packages", "ServerPackages", "DevPackages",
             "_Index", "build", "dist", "out", ".venv", "venv", "__pycache__"}

_LONG_OPEN = re.compile(r"\[(=*)\[")


def mask_both(src):
    """One pass over the source, three results: (code, strs, comments).
    code = strings and comments blanked; strs = only comments blanked."""
    strs, comments = mask(src, keep_strings=True, _spans=True)
    spans = comments.pop("__string_spans__")
    out = list(strs)
    for a, b in spans:
        for k in range(a, b):
            if out[k] != "\n":
                out[k] = " "
    return "".join(out), strs, comments


def mask(src, keep_strings=False, _spans=False):
    """Return (code, comments).

    code     -- same length as src; string bodies and comments replaced by spaces
                (quotes are kept so `"..."` still looks like a string literal).
    comments -- dict {line_number (1-based): comment text} (first comment per line,
                long comments are attached to the line they start on).
    """
    out = list(src)
    comments = {}
    spans = []
    i, n = 0, len(src)
    line = 1

    def blank(a, b):
        for k in range(a, b):
            if out[k] != "\n":
                out[k] = " "

    while i < n:
        c = src[i]
        if c == "\n":
            line += 1
            i += 1
            continue
        # comment
        if c == "-" and src.startswith("--", i):
            start = i
            m = _LONG_OPEN.match(src, i + 2)
            if m:
                close = "]" + m.group(1) + "]"
                end = src.find(close, m.end())
                end = n if end == -1 else end + len(close)
            else:
                end = src.find("\n", i)
                end = n if end == -1 else end
            text = src[start:end]
            comments.setdefault(line, text)
            line += text.count("\n")
            blank(start, end)
            i = end
            continue
        # long string
        if c == "[":
            m = _LONG_OPEN.match(src, i)
            if m:
                close = "]" + m.group(1) + "]"
                found = src.find(close, m.end())
                body_end = n if found == -1 else found
                end = n if found == -1 else found + len(close)
                line += src.count("\n", i, end)
                spans.append((m.end(), body_end))
                if not keep_strings:
                    blank(m.end(), body_end)
                i = end
                continue
        # quoted string / interpolated string
        if c in "\"'`":
            q = c
            j = i + 1
            while j < n:
                d = src[j]
                if d == "\\":
                    j += 2
                    continue
                if d == q or d == "\n" and q != "`":
                    break
                j += 1
            end = min(j + 1, n)
            line += src.count("\n", i, end)
            spans.append((i + 1, end - 1))
            if not keep_strings:
                blank(i + 1, end - 1)
            i = end
            continue
        i += 1
    if _spans:
        comments["__string_spans__"] = spans
    return "".join(out), comments


def context_of(path):
    """Guess where a script runs: 'server', 'client', 'plugin', '*-module' or 'module'.

    Understands Rojo names (X.server.luau, X.client.luau, init.server.luau) and Studio
    Script Sync names (X.local.luau = LocalScript, X.legacy.luau, X.plugin.luau).
    """
    p = path.replace("\\", "/")
    name = os.path.basename(p).lower()
    low = "/" + p.lower()
    if ".plugin." in name:
        return "plugin"
    if ".server." in name or name.startswith("server."):
        return "server"
    if ".client." in name or ".local." in name or name.startswith("client."):
        return "client"
    server_dir = any(x in low for x in ("/serverscriptservice/", "/serverstorage/", "/server/", "/serverpackages/"))
    client_dir = any(x in low for x in ("/starterplayer", "/startergui/", "/client/", "/replicatedfirst/", "/startercharacterscripts/"))
    if ".legacy." in name:  # legacy RunContext: decided by the container
        return "client" if client_dir else "server"
    if server_dir:
        return "server-module"
    if client_dir:
        return "client-module"
    return "module"


_TEST_RX = re.compile(r"(\.(spec|test|story|bench)\.luau?$)|(/(__tests__|tests?|specs?|mocks?|stories|benchmarks?|testez|jest)/)", re.I)


_TEST_NAME_RX = re.compile(r"[a-z0-9_]Tests?\.(server\.|client\.)?luau?$")


def is_test_file(path):
    """Spec, story, benchmark and mock files: security/data/performance rules are skipped there."""
    p = "/" + path.replace("\\", "/")
    return bool(_TEST_RX.search(p) or _TEST_NAME_RX.search(p))


def block_after(lines, i, limit=60):
    """Lines of the block opened on line i (1-based), found by indentation: everything
    until a line indented no deeper than line i. Returns [(line_number, text), ...]."""
    def indent(s):
        return len(s) - len(s.lstrip(" \t"))
    base = indent(lines[i - 1])
    out = []
    for j in range(i + 1, min(i + limit, len(lines)) + 1):
        ln = lines[j - 1]
        if ln.strip() and indent(ln) <= base:
            break
        out.append((j, ln))
    return out


_CONNECT = re.compile(r"\.(OnServerEvent)\s*:\s*(?:Connect|Once|ConnectParallel)\s*\(\s*|\.(OnServerInvoke)\s*=\s*")


def _split_params(text):
    """Split a parameter list on top-level commas and drop type annotations."""
    out, depth, cur = [], 0, ""
    for ch in text.replace("->", "  "):
        if ch in "({<[":
            depth += 1
        elif ch in ")}>]":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    return [p.split(":")[0].strip() for p in out if p.strip()]


def _params_from(lines, i, col):
    """Parameter names of the `function(` that starts at or after (line i, column col).
    Handles parameter lists spread over several lines and nested parentheses in types."""
    text = "\n".join([lines[i - 1][col:]] + lines[i:i + 12])
    m = re.match(r"\s*function\s*[\w.:]*\s*(?:<[^>]*>)?\s*\(", text)
    if not m:
        return None
    depth, j = 1, m.end()
    while j < len(text) and depth:
        depth += text[j] == "("
        depth -= text[j] == ")"
        j += 1
    return _split_params(text[m.end():j - 1])


def server_handlers(lines):
    """Find every server-side remote handler in masked code lines.

    Yields dicts: line (where it is connected), remote (expression before .OnServerEvent),
    kind ('event'|'invoke'), params (names incl. player), def_line (where the function body
    starts), body [(line_number, text)], named (handler is a named function or None).
    Handlers given by name (`Connect(onBuy)`, `OnServerInvoke = handle`) are resolved to
    their definition in the same file; unresolved ones are yielded with params None."""
    for i, ln in enumerate(lines, 1):
        for m in _CONNECT.finditer(ln):
            kind = "event" if m.group(1) else "invoke"
            remote = re.search(r"([\w.\[\]\"':()]+)$", ln[:m.start()])
            rest = ln[m.end():]
            h = {"line": i, "kind": kind, "remote": remote.group(1) if remote else "?", "named": None}
            if re.match(r"\s*function\b", rest):
                h.update(params=_params_from(lines, i, m.end()), def_line=i, body=block_after(lines, i, 80))
                yield h
                continue
            nm = re.match(r"\s*([A-Za-z_][\w.:]*)\s*(?:\)|$|,)", rest)
            if not nm:
                continue
            name = nm.group(1)
            h["named"] = name
            last = re.split(r"[.:]", name)[-1]
            found = None
            for j, l2 in enumerate(lines, 1):
                d = re.search(r"\bfunction\s+(?:[\w.]+[.:])?" + re.escape(last) + r"\s*(?:<[^>]*>)?\s*\(|\b"
                              + re.escape(last) + r"\s*(?::[^=]+)?=\s*function\s*\(", l2)
                if d:
                    found = (j, l2.find("function", d.start()))
                    break
            if found:
                params = _params_from(lines, found[0], found[1])
                if params is not None and re.search(r"function\s+[\w.]+:" + re.escape(last), lines[found[0] - 1]):
                    params = ["self"] + params  # method syntax; the connect site decides what arrives
                h.update(params=params, def_line=found[0], body=block_after(lines, found[0], 80))
            else:
                h.update(params=None, def_line=None, body=[])
            yield h


def changed_lines(path):
    """Set of line numbers changed vs git HEAD for one file. None = unknown (no git,
    untracked or new file): callers should then treat every line as changed."""
    import subprocess
    d = os.path.dirname(os.path.abspath(path)) or "."
    try:
        r = subprocess.run(["git", "-C", d, "diff", "-U0", "HEAD", "--", os.path.abspath(path)],
                           capture_output=True, text=True, timeout=10, stdin=subprocess.DEVNULL)
        if r.returncode != 0:
            return None
        t = subprocess.run(["git", "-C", d, "ls-files", "--error-unmatch", os.path.abspath(path)],
                           capture_output=True, text=True, timeout=10, stdin=subprocess.DEVNULL)
        if t.returncode != 0:
            return None
    except Exception:
        return None
    out = set()
    for m in re.finditer(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@", r.stdout, re.M):
        start, n = int(m.group(1)), int(m.group(2) or 1)
        out.update(range(start, start + max(n, 1)))
    return out


def iter_files(paths):
    """Yield every .luau/.lua file under the given paths, skipping vendored packages."""
    for root in paths:
        if os.path.isfile(root):
            if root.endswith(LUAU_EXT):
                yield root
            continue
        for d, dirs, files in os.walk(root):
            dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS and not x.startswith("."))
            for f in sorted(files):
                if f.endswith(LUAU_EXT):
                    yield os.path.join(d, f)


def read(path):
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read()


def git_changed(root="."):
    """Files changed vs HEAD plus untracked files, or None if git is unavailable."""
    import subprocess
    try:
        a = subprocess.run(["git", "-C", root, "diff", "--name-only", "HEAD"],
                           capture_output=True, text=True, check=True, stdin=subprocess.DEVNULL).stdout.split()
        b = subprocess.run(["git", "-C", root, "ls-files", "--others", "--exclude-standard"],
                           capture_output=True, text=True, check=True, stdin=subprocess.DEVNULL).stdout.split()
    except Exception:
        return None
    return [os.path.join(root, f) for f in a + b if f.endswith(LUAU_EXT) and os.path.exists(os.path.join(root, f))]
