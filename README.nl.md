# Roblox Dev Kit (Nederlands)

Een Claude-plugin voor Roblox-ontwikkeling in Luau: 32 skills, 7 agents, 13 scripts, een automatische lint-hook en een eigen, zuinige MCP-server. Hij schrijft veilige, snelle en moderne Luau, controleert games op exploits en dataverlies, ontwerpt UI die er niet gegenereerd uitziet, helpt bij remakes en houdt alles aan een vaste anti-AI-slop-standaard.

Werkt met **Rojo** en **Studio Script Sync**, allebei volledig: de plugin leest je projectbestand of je sync-mappen en weet zo wat elk script in Studio wordt en waar het draait. Projecten die **alleen in Studio** bestaan werken via de ingebouwde MCP-server van Roblox Studio.

## Installeren

```
/plugin marketplace add SnepCnep/clauderoblox
/plugin install roblox-devkit@roblox-devkit
```

Voor de scripts en de hook is Python 3.8 of nieuwer nodig (geen extra packages). Zonder Python werkt de plugin ook, alleen de hook doet dan niets.

Optioneel: koppel de MCP-server van Roblox Studio (zie [docs/studio-mcp.md](docs/studio-mcp.md)) voor playtests en screenshots. Dat is traag en kost veel tokens, dus de plugin gebruikt hem alleen als je erom vraagt. Met Rojo of Script Sync past Claude de bestanden aan en neemt Studio ze vanzelf over.

## Wat zit erin

- **Bouwen**: projectgeheugen (`rbx-init`), architectuur, code schrijven, remotes/netwerk, DataStores, monetisatie, input (`rbx-input`), NPC's (`rbx-npc`), animatie (`rbx-animation`), geluid (`rbx-audio`), vertalen (`rbx-localization`), camera en 2D (`rbx-camera`), effecten (`rbx-vfx`), belichting (`rbx-lighting`) en game design (`rbx-game-design`).
- **Eerlijke multiplayer**: `rbx-server-authority` voor Server Authority (de server bepaalt de physics, met voorspelling op de client).
- **Design en remakes**: `rbx-design` (designsysteem, UI voor telefoon/console/pc, game feel) en `rbx-remake` (je eigen oude game moderniseren, of een game-idee namaken met eigen code en assets).
- **Kwaliteit**: security, optimalisatie, deslop (AI-slop opruimen), review, debuggen, testen en een release-check.
- **Assets maken**: geluidseffecten als WAV (`rbx-make-sfx`), eigen emoji's, stickers en iconen als PNG met sprite sheet (`rbx-make-emoji`), gedetailleerde 3D-modellen en scènes als GLB met ingebakken kleuren, met een bibliotheek van 64 modellen, glad of in stud-stijl, inclusief voertuigen (`rbx-make-3d`) en kant-en-klare particle-effecten (`rbx-vfx`).
- **GUI maken**: HUD, shop, inventory, dialogen en meldingen in simulator-stijl als één Luau-module met voorbeeldplaatje (`rbx-make-gui`).
- **Werkwijze**: `rbx-studio` (Studio MCP), `rbx-tooling` (Script Sync, Rojo, Rokit, selene, StyLua, luau-lsp, CI) en `rbx-liveops` (analytics, veilig updaten, feature flags).
- **Agents**: architect, security-auditor, perf-analyst, verifier, ui-reviewer en playtester (lezen alleen) en de remaker (past bestanden aan).
- **API-controle**: `rbx_api.py` en de tool `rbx_api` leggen code naast de echte Roblox API-dump. Verzonnen methodes, classes, services en Enum-items worden zo gevonden voordat ze in Studio belanden.
- **MCP**: de server `devkit` met 8 tools die alleen lezen en compacte, gecachete resultaten geven (werkt in Claude Code, Claude Desktop, Cursor en andere clients) en `rbx_mcp.py`, een client voor scripts en CI die ook de MCP-server van Roblox Studio kan aanroepen. Zie [docs/mcp.md](docs/mcp.md).
- **Scripts**: `rbx_lint.py` (68 regels, ook voor waar elk script draait, uit je Rojo-project of Script Sync-mappen), `rbx_remotes.py` (kaart van alle remotes met risico), `rbx_graph.py` (cirkel-requires, client die servercode laadt, ongebruikte modules), `rbx_inventory.py`, `rbx_doctor.py` (controle van je tools) en `rbx_modernize.py` (veilige automatische modernisering met .bak-backups).
- **Extra**: startbestanden in `templates/`, de antwoordstijl `rbx-terse`, 9 evals, een workflow `full-audit` en drie skills voor Studio Assistant (`studio-skills/`).

## Voorbeelden

- "Zet dit project op"
- "Maak een shop waar spelers speed coils kopen met coins"
- "Is mijn game veilig tegen exploiters?"
- "Spelers speedhacken in mijn racegame"
- "Mijn server laggt na 20 minuten"
- "Maak mijn inventory-UI opnieuw, hij ziet er slecht uit op telefoons"
- "Remake mijn obby uit 2017 met moderne code"
- "Zet mijn Studio-game in git"
- "Kan ik dit publishen?"

De skills reageren op Nederlands en Engels. De instructies zelf zijn Engels, zodat de repo openbaar bruikbaar is.

Licentie: MIT. Niet verbonden aan Roblox Corporation.
