---
name: rbx-make-3d
description: Make detailed 3D models, vehicles and whole scenes for a Roblox game from a description - GLB meshes with baked colours, in a smooth style or the stud style (models rebuilt from studded blocks, as in simulator games). Library of 64 models - trees, rocks, weapons, chests, eggs, ores, shop stands, machines, gears, furniture, houses, towers, cars, trucks, bus, tank, helicopter, airplane, boat, train. Checks triangle limits, renders previews. Use for "3D maker", "make a model", "maak een 3D model", "stud style", "studded egg/chest/building", "pet egg", "make a car/vehicle", "detailed props", "build a scene", "generate a mesh", "import GLB/OBJ", "too many triangles".
---

# Make 3D things

`rbx_mesh.py` turns a JSON description into a `.glb` with colours baked into the vertices, so a whole model imports as one coloured MeshPart. Claude writes the description, renders a preview, **looks at it** and improves it. Two or three rounds of looking and fixing is the normal way to a good model; do not stop at the first render.

All commands: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/py.sh" "${CLAUDE_PLUGIN_ROOT}/scripts/rbx_mesh.py" <command>`

| Command | Use |
|---|---|
| `list` | The library (64 models) |
| `shapes` | Every shape with its arguments, every modifier and field. Read this before writing a spec |
| `spec <name>` | A library model as a spec: the fastest start is to change one that is close |
| `example-spec`, `example-scene` | A small custom model; a scene that places library models |
| `preview <names> / --spec f.json --out p.png` | Picture from two sides (`--views 4` for all round). Then Read the PNG |
| `make <names> / --spec f.json --out dir` | Writes `.glb` and `.parts.json`; `--detail low|medium|high`, `--variations n`, `--split`, `--obj`, `--scale`, `--style stud|blocks`, `--parts` |
| `check file.glb|obj` | Triangles and size of any model file |

## Pick the route

| The thing | Route |
|---|---|
| In the library, or close to it | `make`, or `spec <name>` and edit |
| A prop, plant, building, vehicle, simple creature | Write a spec (below) |
| A scene: camp, village corner, island, room | A spec that places library models with `{"use": "lib:<name>"}` plus your own parts |
| Blocky builds that should look like Roblox parts, or need moving pieces | Parts through the Studio MCP (`rbx-studio`) |
| Realistic characters, faces, animals with anatomy, rigged or textured hero assets | Not this tool. Say so: a modeller in Blender, or Roblox's own generation (`https://create.roblox.com/docs/parts/model-generation`, check its status and limits) |

## How to model something well

Work in this order, and look at a preview after each step:

1. **Silhouette and proportions.** Block the big forms first. A character is about 5 studs tall: a door is 6-7, a sword 4, a tree 12-25, a coin 1. Exaggerate: thicker handles, bigger heads, wider roofs read better in a game than true proportions.
2. **The right shape for each form.**
   - Turned things (bottles, pillars, cups, domes, barrels, towers, mushrooms): `lathe` with `smooth`.
   - Flat things with an outline (blades, leaves, shields, signs, fins, roofs, gears): `extrude` with `bevel`.
   - Long bending things (trunks, branches, handles, horns, tails, pipes, ropes, arms): `tube` with a path and a radius per point.
   - Boxes that are *made* objects (furniture, chests, beams, bricks, devices): `rounded_box`. A plain `box` looks unfinished except for walls and panels.
   - Soft and living things (bodies, heads, foliage, clouds, rocks, drips, flames): `blob`, then `{"smooth": 2}`.
3. **Secondary forms.** Rims, bands, trims, collars, feet, frames, caps: the pieces that make an object look constructed. Most models need 8-25 parts; three parts is a placeholder.
4. **Repetition with variation.** `radial`, `repeat` and `mirror` for studs, planks, petals, battlements, teeth; add `vary` so natural things are not identical.
5. **Surface.** `noise` on rock, bark and foliage (after `subdivide` if the shape is coarse); `flat: true` with `jitter` for a faceted hand-made look; `bend`, `twist`, `taper` to take the stiffness out; `bulge` for sails, cushions and curved plates.
6. **Colour.** Give almost every part a `color2` gradient (darker low, lighter high; `axis: "radial"` for discs and tree layers). Keep `shade` on. Three or four hues per model plus one accent; reuse the game's palette.
7. **Glow and glass.** Put `material: "Neon"` (or Glass, Metal...) on parts that need it; they become their own MeshPart.

Recipes for common subjects and the mistakes to look for are in `references/modeling.md`.

## Size: build at character scale

A Roblox character is about 5 studs tall. Doors are 7-10 studs, a storey 11-15, a car 14-18 long, a tree 20-30, a pet egg 5-9. Library models are already at these sizes. In a spec set `"scale"` (or `--scale` on the command line); `make` prints the size and how many character-heights tall the model is, and `preview` draws a grey 5-stud figure next to it (`--no-avatar` to leave it out). A model that looks right in a preview but is 2 studs tall is a common mistake: read the size line.

## Stud style

The look of simulator and classic-style games and of the "stud" packs on the Creator Store: chunky forms, very saturated flat colours, the stud pattern on every surface, often a black outline. Those packs are built from ordinary Roblox Parts (boxes) whose faces use the stud surface; an egg is around 40-50 parts. There are three ways to get it, in order of how close they are to that:

| Want | Command | Result |
|---|---|---|
| The real thing: Parts with stud surfaces | `make <names> --style blocks --block-size 1 --parts [--outline]` | `<name>.rbxmx` to drag into Studio and `<name>.build.luau` to run in the command bar or through the Studio MCP. Boxes merged into few parts, flat design colours, on the stud grid |
| A mesh that looks built from blocks | `make <names> --style blocks --blocks 10 --studs mark|round|all|none` | `.glb`: `mark` draws the square stud marks on every face, `round` puts raised round studs on top |
| The clean model with studs added | `make <names> --style stud [--stud-size 1.5]` | `.glb`: shapes unchanged, chunky round studs on every flat top (the look of brick-built town and prop packs) |

- **Block size decides the look.** With `--block-size 1` one cube is one stud and the stud pattern lines up with a stud baseplate. Fewer, bigger blocks read as chunky and cute: aim for 6-10 blocks along the longest side of an egg or pickup, 12-20 for buildings and vehicles. Details thinner than a block vanish; scale the model up (`--scale`) rather than shrinking the blocks.
- **Colours**: bright and flat. Parts take the `color` of each piece of the design (no gradients); choose saturated values and clearly different neighbours (yellow frame, black belt, cyan screen).
- **Stud surfaces show on Plastic only**, so block parts are Plastic; glowing pieces become Neon parts without studs.
- **`--outline`** adds a black `Highlight` to the model for the outlined look. Many visible Highlights at once are limited by the engine: use it on the hero objects, not on every prop.
- **Packs**: tiers and rarities are the same model with other colours and a little decoration (common, rare, epic, legendary; normal, gold, diamond). `make egg --recolor '#FFE9A8=#4CC9F0' '#FF8FBE=#1D7BE0' --scale 2.4 --name egg_rare ...` swaps colours without editing the spec (`spec <name>` shows which colours a model uses); make rarer ones slightly bigger.
- Preview with `preview <names> --style blocks --block-size 1 --outline`: it is drawn from the same blocks and flat colours the parts export writes, so it is a fair picture of the model's shape and colours. What it cannot show is Roblox's own stud texture, lighting and shadows.
- Design for the grid: give every piece a thickness of at least one block and sizes in whole blocks (see `spec treadmill`), and pick colours that differ clearly; nearby shades collapse into one.
- Honest status: the `.rbxmx` and the builder script have not been opened in Studio from here. The builder script uses only APIs verified against the API dump and is the safer of the two; if the `.rbxmx` does not load, use the script.

## Vehicles

Library: `sports_car`, `police_car`, `pickup_truck`, `monster_truck`, `bus`, `formula_racer`, `tank`, `tractor`, `steam_train`, `helicopter`, `airplane`, `speedboat`, `ufo`. `spec <name>` shows how each is built: a side outline given width (`extrude` with a large `bevel`), a glass cabin slice, roof, bumpers, lights, wheel arches, and wheels.

- The front is +Z. The four wheels are top-level parts named `wheel_front_left` etc.: `make --split` writes them as separate meshes so they can spin.
- Only generic designs. Real makes and models (names, badges, exact body shapes) are trademarks: build "a red sports car", not a named one, and say so if asked for a brand.
- The mesh is the look, not the vehicle. To drive it in Roblox: weld the body to a `VehicleSeat`; connect each wheel to the body with a `HingeConstraint` (motor on the driven wheels, steering on the front); use simple invisible Cylinder parts as the physical wheels and weld the wheel meshes to them; body collision as a Hull or boxes, and keep wheels from colliding with the body (collision groups). Constraint and seat properties: check with `rbx_api.py lookup HingeConstraint` and `lookup VehicleSeat` before writing the script, then `rbx-write-code`.
- Budget: 5,000-8,000 triangles at medium detail; `--detail low` for traffic and parked cars.

## Models from elsewhere

Generated or downloaded models (for example from an AI model generator or a model library) come in through the same importer as GLB, FBX or OBJ. Before using one: read its licence (some libraries are CC0 or CC BY, and neither covers someone else's characters or brands), run `rbx_mesh.py check <file>` for triangles and size, and expect to reduce triangles or textures. Characters and textured hero assets are a job for those tools; consistent props, stud-style packs and scenes are a job for this one.

## Look, then judge

Read the preview and check, in this order: does the silhouette read at thumbnail size; are proportions right; is anything floating, poking through or missing from the back view; is there a flat unbevelled box where a made object should be; does every material have its own value (not everything mid-brown); is the detail where the eye goes. Fix the worst thing and render again. The preview is a plain render with a fixed light: it shows form and colour, not Roblox's lighting or materials.

## Numbers and limits

- `make` prints triangles, size and problems; exit code 1 means a problem. A mesh may have 20,000 triangles (`https://create.roblox.com/docs/art/modeling/specifications`); bigger models are cut into several meshes automatically.
- Budget by use: a prop repeated many times 300-1,500 triangles; a hero prop 2,000-8,000; a scene piece up to the limit. `--detail low` for things seen from far or placed in numbers. Blob `resolution` and sphere `detail` are the expensive knobs.
- No UV maps (colour and material, no image textures), no rigs or animation, no thin open surfaces (everything is a closed solid).

## Into Studio

1. File > Import 3D, pick the `.glb`. Check the size in the import preview against `size_studs` in `<name>.parts.json`.
2. Set each imported MeshPart's `Color` to white (255, 255, 255): vertex colours are multiplied by the part colour, and the import default is grey. Set the materials listed in `.parts.json`.
3. If colours look too pale or too dark compared with the preview, make again with `--linear` (or without it) and re-import: which colour space the importer expects for vertex colours has not been verified here. `--no-vertex-colors --split` gives plain coloured parts instead.
4. `CollisionFidelity` Box or Hull for props, `Anchored` for static things, one template in storage that code clones. With the Studio MCP connected Claude can do steps 2 and 4 after the user has imported.

## Rights

Original designs only: no recreations of another game's recognisable models, characters or branded objects.

## Output

The route, the files, the preview you looked at and what you changed after looking, triangles and size per model, the import steps left for the user, and what is unverified (the look under Studio lighting, colours after import). Then `../rbx-write-code/references/anti-slop.md`.
