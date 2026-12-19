# Modelling recipes

Sizes in studs, ground at y = 0. Run `rbx_mesh.py shapes` for exact arguments and `rbx_mesh.py spec <name>` to read a finished example of each recipe.

## Subjects

| Subject | Build it from | Example |
|---|---|---|
| Conifer | `tube` trunk with a flared base, radial `tube` roots, 4-6 stacked `lathe` skirts with a drooping rim, `noise`, `flat` + `jitter`, radial gradient | `pine_tree` |
| Leafy tree | curved `tube` trunk, radial branches, canopy `blob` of 6-9 spheres with high `blend`, `smooth` then `noise` | `oak_tree` |
| Palm, fern, grass | `extrude` leaf outline, `subdivide` then `bend`, `radial` with `vary` | `palm_tree`, `flower` |
| Rock, boulder, cliff piece | `sphere` detail 3, non-uniform `scale`, strong `noise`, `flat` + `jitter`; add two small ones beside it | `rock` |
| Bush, cloud, smoke | `blob` of spheres, flat bottom by subtracting a box | `bush`, `cloud` |
| Crystal, gem | 6-8 sided `lathe`, `flat`, tilted copies around a centre, light gradient to the tip | `crystal_cluster`, `gem` |
| Sword, dagger, spear | `extrude` blade with a large `bevel` (gives the edge), `tube` guard, `cylinder` grip with repeated `torus` wraps, `lathe` pommel | `sword` |
| Axe, hammer, tool | curved `tube` handle with `squash`, bevelled `extrude` or `rounded_box` head, collar | `axe` |
| Shield, sign, plaque | two stacked `extrude` outlines (rim, face) with `smooth`, raised emblem, rivets with `mirror` + `repeat` | `shield`, `signpost` |
| Bottle, vase, cup, lamp | one `lathe` with `smooth`; for an open top bring the profile back down the inside | `potion`, `trophy` |
| Chest, crate, furniture | `rounded_box` body, bands and beams slightly proud of the surface, feet, lock, studs | `chest`, `crate` |
| Barrel, bucket, pot | `lathe` with few sides and a low `crease` so staves show, `torus` hoops | `barrel`, `well` |
| House | stone base, walls, corner beams, `extrude` triangle roof with overhang, chimney, door with `arch` frame, a `window` component used four times | `house` |
| Tower, wall | `lathe` with `crease` 20 and `jitter` for stone, corbel ring, radial merlons, `arch` windows | `tower` |
| Lamp, lantern, torch | dark metal `lathe` base and cap, radial bars, a `material: "Neon"` core | `lantern`, `lamp_post` |
| Fire, magic, energy | `blob` of capsules that taper to a point, `twist`, gradient, Neon; a smaller brighter core inside | `campfire` |
| Vehicle, rocket, machine | `lathe` or `rounded_box` hull, radial fins or wheels, rings for trim, a glass piece | `rocket` |
| Cute creature | `blob` body (ellipsoids, capsule limbs, flat bottom), eyes as a component: white, pupil, glint | `slime`, `duck` |
| Figure made of balls | stacked `sphere`s with slight `noise`, `tube` arms, accessories | `snowman` |
| Car, truck | side outline with `extrude` and a big `bevel`, glass cabin slice, roof, bumpers, lights, arches, four wheel groups | `sports_car`, `pickup_truck` |
| Aircraft, boat | `lathe` fuselage laid along Z or a carved `blob` hull, `extrude` wings and fins, radial blades | `airplane`, `helicopter`, `speedboat` |
| Tracked or heavy machine | `extrude` hull and track outline, repeated road wheels, `lathe` turret or `rounded_box` cab | `tank`, `tractor`, `steam_train` |
| Machine, mechanism | `rounded_box` housing, `gear` shapes with hubs, `tube` pipes with flanges, gauges, levers, Neon screen and buttons | `machine`, `gears` |
| Pet egg, collectible | egg-profile `lathe`, spots as half-sunk spheres or colour bands as stacked lathe slices, a base | `egg`, `egg_striped` |
| Ore, pickup | noisy `sphere` rock with bright faceted crystals poking out | `ore` |
| Shop, stand, furniture | counter and posts from `rounded_box`, striped awning from alternating coloured slats, goods on top; cushions with `bulge` | `shop_stand`, `sofa`, `bench` |
| Anything in stud style | make it smooth first, then `--style stud --blocks 12-20` | any model |
| A scene | a ground `lathe` disc with noise, then `{"use": "lib:<name>", "at", "rotate", "scale", "seed"}` for each model, plus custom parts | `example-scene` |

## Blob tips

- Items: sphere, ellipsoid, capsule (with `r2` for a taper), box. `blend` 0.2-0.4 keeps forms distinct, 0.6+ melts them.
- Stand it on the ground by subtracting a box under y = 0.
- `resolution` 24-36 is enough for most; details smaller than two grid cells disappear. Add small features (eyes, beaks, horns) as separate parts instead.
- Follow with `{"smooth": 2}`; add `noise` after that for foliage or rock.

## Common mistakes to look for in the preview

| You see | Fix |
|---|---|
| Looks like stacked primitives | Add secondary forms and bevels; replace `box` with `rounded_box`; add a gradient |
| Everything the same brightness | Give each material a clearly different value; add `color2` |
| Stiff and symmetrical nature | `vary` on radial copies, a curved `tube` path, a small `bend`, different `seed`s |
| Noise does nothing or looks blocky | `{"subdivide": 1-2}` before `noise`; lower `scale` for bigger bumps |
| A part floats or pokes through | Check `at` against the neighbour's size; look at the back view |
| Faceted where it should be smooth (or the reverse) | `crease`: 0 or `flat` for facets, 35 default, 60+ for fully smooth |
| Thin parts vanish or flicker | Keep thickness above about 0.03 studs; overlap parts slightly instead of touching exactly |
| Too many triangles | Lower `sides`, sphere `detail`, blob `resolution`, or use `--detail low`; fewer copies |
