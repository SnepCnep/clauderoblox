# Agents

| Agent | Edits files? | Use it for |
|---|---|---|
| `rbx-architect` | no | Plan a game or big feature: systems, remotes with validation, data shape, build order |
| `rbx-security-auditor` | no | Full-game exploit and policy audit with concrete attack descriptions |
| `rbx-perf-analyst` | no | Ranked performance findings, measured in Studio when connected |
| `rbx-verifier` | no | Independent check of new code before "done" (it did not write the code, so it is not grading itself) |
| `rbx-ui-reviewer` | no | Looks at a UI screen in Studio (screenshots, measured sizes) and returns a prioritised fix list |
| `rbx-playtester` | no | Run a test plan in Studio: movement, input, UI screenshots, console, exploit attempts |
| `rbx-remaker` | yes | Modernize one system at a time (scripted fixes + manual items), keeping saves compatible |

The read-only agents inherit every tool except the ones that change things (`Edit`, `Write`, and Studio's `multi_edit`, asset and place tools), so they work whether Studio was connected as `Roblox_Studio` or through Roblox's official `Roblox Studio` plugin. If your Studio server has yet another name, add its write tools to `disallowedTools` in `agents/`.
