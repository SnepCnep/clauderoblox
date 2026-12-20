#!/usr/bin/env python3
"""rbx_mcp.py - a small MCP client (stdio) for scripts, hooks and CI. Python 3.8+, no packages.

It talks to any stdio MCP server, with two shortcuts:
  --server devkit   the Roblox Dev Kit server in this plugin (default)
  --server studio   Roblox Studio's built-in MCP server (Studio must be running with
                    Assistant > Manage MCP Servers > "Enable Studio as MCP server" on)
  --cmd "..."       any other server command line

Use it to drive tools without an AI in the loop: list what a server offers, read a tool's
input schema, call a tool, or run the same call in CI.

Usage:
  rbx_mcp.py tools                               list tools (name + first line of description)
  rbx_mcp.py schema rbx_lint                     input schema of one tool
  rbx_mcp.py call rbx_api '{"verify": ["Humanoid:MoveTo"]}'
  rbx_mcp.py call rbx_check changed=true         key=value arguments (values parsed as JSON when possible)
  rbx_mcp.py --server studio tools
  rbx_mcp.py --server studio studios             shortcut for the list_roblox_studios tool
  rbx_mcp.py --server studio call get_console_output '{"studio_id": "..."}'
Options: --json (raw result), --timeout SECONDS (default 60), --cwd DIR (server working directory),
         --era legacy|modern|auto (protocol era; default legacy)

Exit code: 0 ok, 1 the tool reported an error, 2 could not start or talk to the server.
As a library: `with McpClient(cmd) as c: c.tools(); c.call("name", {...})`.
"""
import argparse
import json
import os
import platform
import queue
import shlex
import subprocess
import sys
import threading

PROTOCOL = "2025-06-18"          # legacy handshake version this client asks for
MODERN = "2026-07-28"            # stateless revision: per-request _meta, no handshake
CLIENT_INFO = {"name": "rbx_mcp", "version": "0.10.0"}


class McpError(Exception):
    pass


class McpClient:
    """Minimal MCP client over stdio (newline-delimited JSON-RPC 2.0)."""

    def __init__(self, cmd, cwd=None, env=None, timeout=60, era="legacy"):
        """era: "legacy" = initialize handshake (works with every current server);
        "modern" = stateless 2026-07-28 requests; "auto" = probe with server/discover
        (3 s) and fall back to the handshake, as the 2026-07-28 spec describes for stdio."""
        self.cmd, self.timeout, self._id = cmd, timeout, 0
        self.server_info, self.protocol, self.modern, self.instructions = {}, None, False, None
        self._era = era
        try:
            self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                         cwd=cwd, env=env, text=True, encoding="utf-8", bufsize=1)
        except OSError as e:
            raise McpError("could not start server %r: %s" % (cmd[0], e))
        self._q = queue.Queue()
        self._stderr = []
        threading.Thread(target=self._pump, args=(self.proc.stdout, self._q.put), daemon=True).start()
        threading.Thread(target=self._pump, args=(self.proc.stderr, self._stderr.append), daemon=True).start()
        self._initialize()

    @staticmethod
    def _pump(stream, sink):
        for line in stream:
            sink(line)
        sink(None)

    def _send(self, msg):
        try:
            self.proc.stdin.write(json.dumps(msg) + "\n")
            self.proc.stdin.flush()
        except (BrokenPipeError, OSError):
            raise McpError("server closed the connection. " + self.stderr_tail())

    def stderr_tail(self):
        text = "".join(x for x in self._stderr[-8:] if x)
        return "Server stderr: " + text.strip() if text.strip() else ""

    def request(self, method, params=None, timeout=None):
        self._id += 1
        mid = self._id
        msg = {"jsonrpc": "2.0", "id": mid, "method": method}
        if self.modern:
            params = dict(params or {})
            params["_meta"] = dict(params.get("_meta") or {}, **{
                "io.modelcontextprotocol/protocolVersion": MODERN,
                "io.modelcontextprotocol/clientInfo": CLIENT_INFO,
                "io.modelcontextprotocol/clientCapabilities": {}})
        if params is not None:
            msg["params"] = params
        self._send(msg)
        while True:
            try:
                line = self._q.get(timeout=timeout or self.timeout)
            except queue.Empty:
                raise McpError("no answer to %s within %s s. %s" % (method, timeout or self.timeout, self.stderr_tail()))
            if line is None:
                raise McpError("server exited before answering %s. %s" % (method, self.stderr_tail()))
            line = line.strip()
            if not line:
                continue
            try:
                data = json.loads(line)
            except ValueError:
                continue  # not protocol output; ignore
            if not isinstance(data, dict):
                continue
            if "method" in data and "id" in data:  # a request from the server (roots, sampling ...): not supported
                self._send({"jsonrpc": "2.0", "id": data["id"], "error": {"code": -32601, "message": "not supported by this client"}})
                continue
            if data.get("id") != mid:
                continue  # notification or stale reply
            if "error" in data:
                raise McpError("%s failed: %s" % (method, data["error"].get("message", data["error"])))
            return data.get("result", {})

    def _initialize(self):
        if self._era in ("modern", "auto"):
            self.modern = True
            try:
                res = self.request("server/discover", {}, timeout=3 if self._era == "auto" else None)
                if MODERN in res.get("supportedVersions", []):
                    self.protocol, self.instructions = MODERN, res.get("instructions")
                    self.server_info = (res.get("_meta") or {}).get("io.modelcontextprotocol/serverInfo", {})
                    return
                raise McpError("server does not support %s (supports %s)" % (MODERN, res.get("supportedVersions")))
            except McpError:
                self.modern = False
                if self._era == "modern":
                    raise
        res = self.request("initialize", {"protocolVersion": PROTOCOL, "capabilities": {}, "clientInfo": CLIENT_INFO})
        self.server_info, self.protocol = res.get("serverInfo", {}), res.get("protocolVersion")
        self.instructions = res.get("instructions")
        self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def tools(self):
        out, cursor = [], None
        while True:
            res = self.request("tools/list", {"cursor": cursor} if cursor else {})
            out += res.get("tools", [])
            cursor = res.get("nextCursor")
            if not cursor:
                return out

    def call(self, name, arguments=None, timeout=None):
        return self.request("tools/call", {"name": name, "arguments": arguments or {}}, timeout)

    def close(self):
        try:
            self.proc.stdin.close()
            self.proc.wait(timeout=3)
        except Exception:
            self.proc.kill()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def text_of(result):
    """Join the text blocks of a tools/call result; other block types are named."""
    out = []
    for block in result.get("content", []):
        out.append(block.get("text", "") if block.get("type") == "text" else "[%s content]" % block.get("type"))
    return "\n".join(out)


def devkit_cmd():
    here = os.path.dirname(os.path.abspath(__file__))
    return [sys.executable, os.path.join(os.path.dirname(here), "mcp", "server.py")]


def studio_cmd():
    system = platform.system()
    if system == "Darwin":
        p = "/Applications/RobloxStudio.app/Contents/MacOS/StudioMCP"
        if os.path.exists(p):
            return [p]
    elif system == "Windows":
        p = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Roblox", "mcp.bat")
        if os.path.exists(p):
            return ["cmd.exe", "/c", p]
    else:
        raise McpError("Roblox Studio does not run on %s, so its MCP server is not available here." % system)
    raise McpError("Roblox Studio's MCP launcher was not found. Install or update Studio, then turn on "
                   "Assistant > ... > Manage MCP Servers > Enable Studio as MCP server.")


def parse_args_list(items):
    if not items:
        return {}
    if len(items) == 1 and items[0].lstrip().startswith("{"):
        return json.loads(items[0])
    if len(items) == 1 and items[0].startswith("@"):
        with open(items[0][1:], encoding="utf-8") as fh:
            return json.load(fh)
    out = {}
    for it in items:
        if "=" not in it:
            raise McpError("arguments must be one JSON object, @file.json, or key=value pairs (got %r)" % it)
        k, v = it.split("=", 1)
        try:
            out[k] = json.loads(v)
        except ValueError:
            out[k] = v
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--server", choices=["devkit", "studio"], default="devkit")
    ap.add_argument("--cmd", help="full command line of another stdio MCP server")
    ap.add_argument("--cwd")
    ap.add_argument("--timeout", type=float, default=60)
    ap.add_argument("--era", choices=["legacy", "modern", "auto"], default="legacy",
                    help="legacy = initialize handshake (default); modern = stateless 2026-07-28; auto = probe, then fall back")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("action", choices=["tools", "schema", "call", "studios", "info"])
    ap.add_argument("rest", nargs="*")
    a = ap.parse_args(argv)
    try:
        cmd = shlex.split(a.cmd) if a.cmd else studio_cmd() if a.server == "studio" else devkit_cmd()
        with McpClient(cmd, cwd=a.cwd, timeout=a.timeout, era=a.era) as c:
            if a.action == "info":
                print(json.dumps({"server": c.server_info, "protocol": c.protocol, "tools": len(c.tools())}, indent=1))
                return 0
            if a.action == "tools":
                tools = c.tools()
                if a.json:
                    print(json.dumps(tools, indent=1))
                else:
                    for t in tools:
                        print("%-26s %s" % (t["name"], (t.get("description") or "").split(". ")[0][:110]))
                return 0
            if a.action == "schema":
                if not a.rest:
                    ap.error("schema needs a tool name")
                match = [t for t in c.tools() if t["name"] == a.rest[0]]
                if not match:
                    raise McpError("no tool named %s on this server" % a.rest[0])
                print(json.dumps(match[0].get("inputSchema", {}), indent=1))
                return 0
            if a.action == "studios":
                name, args = "list_roblox_studios", {}
            else:
                if not a.rest:
                    ap.error("call needs a tool name")
                name, args = a.rest[0], parse_args_list(a.rest[1:])
            res = c.call(name, args)
            print(json.dumps(res, indent=1) if a.json else text_of(res))
            return 1 if res.get("isError") else 0
    except (McpError, ValueError) as e:
        print("rbx_mcp: %s" % e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
