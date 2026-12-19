# Skills for Roblox Studio Assistant

Studio's Assistant supports your own skills (Assistant > ... > Assistant Settings > Skills). They are tied to your Roblox account, load when your request matches their description, and also reach external clients through the Studio MCP server's `skill` tool.

These three files carry the core rules of the Roblox Dev Kit in that format (a single-line `name` and `description`, then instructions; supporting files are not supported there, so each one is self-contained):

- `roblox-devkit-secure-remotes.md`
- `roblox-devkit-safe-data.md`
- `roblox-devkit-no-slop.md`

To use one: create a new skill in the Skills tab and paste the file's contents. They have not been tried inside Studio yet; adjust the wording if Assistant does not pick them up when you expect.
