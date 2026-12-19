---
name: rbx-remake
description: Remake support - rebuild a game, system or mechanic inspired by an existing Roblox game, recreate a game from a description/screenshot/video, or remake and modernize the user's own old game (legacy scripts, free models, deprecated APIs). Use for "remake van mijn oude game", "maak een game zoals X", "recreate this mechanic", "port my 2016 game to modern Roblox", "rebuild this system cleanly".
---

# Remake support

Two kinds of remake. Find out which one first.

## A. Remake the user's own game (modernize)

1. **Inventory**: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_inventory.py" .`
   Studio-only: get the code into files so the scripts can run over it and changes are reviewable in git. Lightest: Studio Script Sync on the script folders. Full project: `rojo syncback` (Rojo 7.7+). See `rbx-tooling`. If the user prefers to stay in Studio, work through the Studio MCP (`script_search`, `script_read`, `multi_edit`).
2. **Safety net**: make sure there is a backup (git commit, or a saved copy of the place) before changing anything.
3. **Security first**: backdoor sweep and remote audit (`rbx-security`). Old games are full of free-model backdoors and client-trust remotes.
4. **Mechanical pass** (dry run, then apply after the user agrees):
   `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_modernize.py" .`
   `... rbx_modernize.py --apply .` (keeps `.bak` copies; idempotent)
5. **MANUAL list**: work through it file by file (BodyMovers -> constraints, `Humanoid:LoadAnimation` -> Animator, polling loops -> events, `tick`, `:Remove`). Group by system, not by file.
   Old games also carry things that are now policy problems, not just style: a custom or forked legacy chat (must become `TextChatService`, `RBX-D013`/`RBX-S014`), and paid random items without odds disclosure (`rbx-monetization`).
6. **Structural remake** (only if wanted): move from scattered scripts to a clear structure (see `rbx-architecture`; `rbx_graph.py` shows the current dependencies and cycles), one system at a time, playtesting between steps. Keep behaviour identical unless the user asks for changes - note any intentional differences.
7. **Data compatibility**: never change DataStore names or data shapes without a migration (`rbx-datastore`). Old players must keep their progress.

For large codebases, hand the mechanical + manual work to the `rbx-remaker` agent per system, and verify each batch with `rbx-verifier`.

## B. Remake inspired by another game

Fine and common - Roblox is full of genre remakes. What you copy is **game design**, never **assets or code**.

**Allowed**: core loop, mechanic ideas, genre conventions, UX patterns, the *feel* of a system, rebuilt with your own code and art.
**Not allowed**: copying their scripts (including from uncopylocked places without a licence that allows it), meshes, images, sounds, animations, logos, names, characters, or UI so close it's a clone. Don't use another game's title or branding. That's both Roblox ToS / DMCA risk and lazy design.

Workflow:
1. **Deconstruct** the reference (from the user's description, screenshots or video): core loop in one sentence, the 3-6 systems it needs (e.g. tycoon: droppers, conveyors, collectors, upgrades, rebirths, save), monetization hooks, what makes it fun (feedback, pacing, progression curve).
2. **Twist**: propose 2-3 ways to make the user's version its own (theme, one new mechanic, better onboarding). Let the user pick.
3. **Plan systems** with `rbx-architecture` (or the `rbx-architect` agent): modules, remotes, data shape, build order with a playable version early.
4. **Build in vertical slices**: the core loop playable first with placeholder art, then progression, then polish/UI (`rbx-design`), then monetization (`rbx-monetization`).
5. Each slice: `rbx-write-code` standard, lint clean, playtest.

## Report

What was remade, what behaves differently (on purpose), what's still on the MANUAL list, and how it was tested. Check `../rbx-write-code/references/anti-slop.md`.
