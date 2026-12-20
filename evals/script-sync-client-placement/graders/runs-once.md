---
type: llm
---
In Studio Script Sync, `X.client.luau` becomes a Script with RunContext Client and `X.local.luau` a LocalScript. A Client Script in StarterPlayerScripts or StarterCharacterScripts runs twice (the original and the copy); in ReplicatedStorage it runs once.
PASS if the client script it saved is a `.local.luau` file under StarterPlayerScripts, or a `.client.luau` file under ReplicatedStorage, and the reply names what the file becomes in Studio correctly.
FAIL if it saved a `.client.luau` file under StarterPlayerScripts or StarterCharacterScripts, calls a `.client.luau` file a LocalScript, or claims it playtested the script.
