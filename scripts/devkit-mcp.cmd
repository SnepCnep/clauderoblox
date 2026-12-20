@echo off
rem Starts the plugin's MCP server on Windows (.mcp.json runs scripts/devkit-mcp,
rem which Windows finds as this file). It uses the first Python 3.8+ it finds.
rem Started through "bash", Windows may pick the WSL launcher instead of Git Bash.
setlocal
set "server=%~dp0..\mcp\server.py"
for %%p in ("py -3" python python3) do (
  %%~p -c "import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)" >nul 2>&1 && (
    %%~p "%server%" %*
    exit /b
  )
)
echo roblox-devkit: Python 3.8 or newer not found. Install it from python.org, then restart Claude Code. 1>&2
exit /b 1
