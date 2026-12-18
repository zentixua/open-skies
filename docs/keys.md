# Keys

Default Options makes the pack's layout the default: a new instance gets it on first launch, and "Reset Keys" in
Controls returns to it. An instance that already has keys in its `options.txt` keeps them on an update, its own
changes included; "Reset Keys" once takes the pack's current layout. NeoForge triggers every action bound to a
pressed key, so mods' defaults that collide are moved. Rules: Minecraft's keys stay where they are; a mod keeps its
own default key where it is free; one key, one action where both could fire; of two actions on one key, the one
used more often keeps it and the other moves to Alt + the same key, or loses its key when its action has a menu.
Sharing a key is allowed only for one meaning in situations that exclude each other (X leaves an aircraft or a
controller). CI checks this on every change (`tools/check_keys.py`).

| key | action |
|---|---|
| Left mouse | attack; in Incoming's binoculars: launch; on a Big Cannons mount: fire |
| R | reload (Point Blank); Tweaked Controllers: center the mouse |
| B | open backpack (Sophisticated Backpacks) |
| Alt+B, V, Y | fire mode, sight, attachments (Point Blank); Alt+Y: its settings |
| G | use or place a block while holding a weapon, whose right click aims (Point Blank) |
| C (hold) | zoom; mouse wheel changes it (Ok Zoomer) |
| X | leave an aircraft (Immersive Aircraft) or a Tweaked Controller |
| Ctrl | sprint; in an aircraft: boost |
| H (hold) | Tweaked Controllers: mouse as joystick; in an aircraft: free look |
| \` | Big Cannons mount: aim or move; in an aircraft: mouse steering on/off |
| Left Alt | Create's schematic menu and toolbox |
| Tab | player list; with Create Aeronautics' physics staff: rotate |
| M, ], [ | world map, its settings, minimap settings (Xaero) |
| U, J, Z, Num + | waypoints, new waypoint, larger minimap, instant waypoint (Xaero) |
| N, ",", "." | projectile camera, targeting map, second key (Incoming) |
| I | camera tilts with the craft (Aeronautics Camera Sync) |
| A, D | on elytra: yaw (Do a Barrel Roll); roll and pitch with the mouse |
| K, O | shaders on/off, shaderpack selection (Iris) |
| Shift, Num 0, Num 1 | details, settings and overlay of Jade |
| Alt+C, Alt+Z, Alt+X | backpack: its inventory upgrades, toggle upgrades 1 and 2 (Sophisticated Backpacks) |
| Caps Lock, Alt+V, Alt+M | push to talk, voice chat menu (mute, groups, settings inside), mute (Simple Voice Chat) |
| ', Alt+G | Open Parties and Claims menu, its party screen (chat and members) |

