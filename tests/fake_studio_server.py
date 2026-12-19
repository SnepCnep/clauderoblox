"""A stand-in for a noisy MCP server, used to test the client: it prints a non-protocol
line, sends a notification and a server-to-client request before answering."""
import json
import sys

for raw in sys.stdin:
    msg = json.loads(raw)
    mid, method = msg.get("id"), msg.get("method")
    if method == "initialize":
        print("starting up (not JSON)", flush=True)
        print(json.dumps({"jsonrpc": "2.0", "method": "notifications/message", "params": {"level": "info", "data": "hi"}}), flush=True)
        print(json.dumps({"jsonrpc": "2.0", "id": mid, "result": {"protocolVersion": "2025-06-18", "capabilities": {"tools": {}},
                                                                  "serverInfo": {"name": "fake-studio", "version": "0"}}}), flush=True)
    elif method == "tools/list":
        print(json.dumps({"jsonrpc": "2.0", "id": 999, "method": "roots/list"}), flush=True)
        print(json.dumps({"jsonrpc": "2.0", "id": mid, "result": {"tools": [
            {"name": "list_roblox_studios", "description": "Lists Studios.", "inputSchema": {"type": "object", "properties": {}}}]}}), flush=True)
    elif method == "server/discover":
        print(json.dumps({"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "Method not found"}}), flush=True)
    elif method == "tools/call":
        name = msg["params"]["name"]
        if name == "list_roblox_studios":
            print(json.dumps({"jsonrpc": "2.0", "id": mid, "result": {"content": [{"type": "text", "text": "[{\"id\": \"studio-1\"}]"}]}}), flush=True)
        elif name == "hang":
            pass
        else:
            print(json.dumps({"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": "unknown tool"}}), flush=True)
