# Changelog

Each released version of Open Skies. A new `version` in `pack/pack.toml` needs its section here; CI builds the
GitHub release notes from it (`tools/release_notes.py`).

## 1.1.1

- Incoming 3.15.2 ([release notes](https://github.com/zentixua/incoming/releases/tag/v3.15.2)).
- Every other mod on its latest version for Minecraft 1.21.1, NeoForge 21.1.268 (the latest for 1.21.1).
- Open Parties and Claims 0.34.1: a party screen with party chat and members, Alt+G (G stays Point Blank's interact).
- Create: Propulsion 2.1, Sophisticated Backpacks, Storage and Core, Sound Physics Remastered, Simple Voice Chat,
  LOD Server Support, Euphoria Patches and Complementary Unbound r5.10.1, AmbientSounds, CreativeCore, 3D Skin Layers,
  and smaller updates.
- Sodium 0.8.13, Sodium Extra and Reese's Sodium Options stay: newer Sodium does not start with the Veil library
  that Sable carries.

## 1.1.0

- Limitless Chat: chat messages and commands are no longer cut at 256 characters. Commands take up to 32,500 characters,
  chat messages up to 500 (operators up to 32,500); a counter in the chat
  box shows the length. Long messages from others stay in the chat as they are, not folded into a book.

## 1.0.6

- Sophisticated Core 1.5.44 and Sophisticated Storage 1.6.24.

## 1.0.5

- Incoming 3.14.2: no haze line at eye level after a nuke, the old dust cloud stays dense from inside, no mushroom
  dust underground ([release notes](https://github.com/zentixua/incoming/releases/tag/v3.14.2)).

## 1.0.4

- B opens the backpack (Sophisticated Backpacks' own key); Point Blank's fire mode moves to Alt+B.
- Every key in the layout is checked against the keys the game registers: none missing, no two actions on one key.
- Keys you already have stay as they are. For the pack's layout: Options → Controls → Key Binds → Reset Keys (this
  also resets your own changes).

## 1.0.3

- Every mod updated to its latest version for Minecraft 1.21.1, NeoForge 21.1.268.
- Create Aeronautics 1.3.3: swivel bearings keep their constraint on reload, Honey Glue no longer lags explosions,
  server-side checks on several packets; its hot air is not drawn while a shaderpack is on.
- Create Propulsion 2.0: RCS thrusters, Lidar, Vector Core, Hush Kit, new plumes. Back up your world first: placed
  Tilt Adapters and Advanced Tilt Adapters stay but no longer work, Wings and Tempered Wings are no longer crafted
  (Copycat Wings replace them), and ComputerCraft thruster methods changed.
- Create: Connected 1.3.4, LOD Server Support 0.24.0, Roxy 0.4.2.1, ModernFix 5.28.0,
  Sophisticated Storage and Core, JEI, GeckoLib, Controlling, CreativeCore, Burnt, MakeUp Ultra Fast 9.6b.
- Sodium, Sodium Extra and Reese's Sodium Options stay on their latest releases: their newer builds are betas that
  Iris does not support yet.

## 1.0.2

- Incoming 3.14.1: smoother after a nuke, no dark "mountains" in the dust haze, no freezes while Flashback records,
  no stutter as the blast wave passes
  ([release notes](https://github.com/zentixua/incoming/releases/tag/v3.14.1)).

## 1.0.1

- Incoming 3.14.0: a new nuclear dust wave, buildings that fall when a strike knocks out their support, flash fires,
  and redstone, Create Display Link, Jade and computer support
  ([release notes](https://github.com/zentixua/incoming/releases/tag/v3.14.0)).

## 1.0.0

First public release.
- Core: Create 6.0.10 with Sable and Create Aeronautics, Incoming 3.13.0, Immersive Aircraft and Man of Many Planes,
  Create Big Cannons, Vic's Point Blank, Propulsion and Aeroworks.
- Survival and exploration: YUNG's structures, Towns and Towers, Farmer's Delight with Create: Central Kitchen,
  Sophisticated Backpacks and Storage, Lootr, Comforts, AppleSkin.
- Servers: Open Parties and Claims, Simple Voice Chat (optional), Chunky, LOD Server Support.
- Long-distance rendering: Voxy through Roxy, on by default.
- Shaderpacks to choose from (none selected): Photon, Complementary Unbound with Euphoria Patches, MakeUp Ultra Fast.
