# FlashPorter

Flash (ActionScript 3) games on the Nintendo 3DS, **translated line by line** to C.

* `tools/as2c`: the translator (as2c). It turns a game's untouched ActionScript and its own Flixel
  (1.x, 2.35, 2.55 or a changed copy) into C. [tools/as2c/README.md](tools/as2c/README.md)
* `tools/as2c/lib`, `tools/as2c/lib_native`, `flash/`: the `flash.*` API (display list, BitmapData,
  text, sound, filters), in AS3 and C. On the 3DS supported bitmap operations are recorded and
  drawn by the GPU.
* `as3/`: the language runtime, with an incremental memory collector.
* `platform/`: `platform/flash` plays the Flash Player's part (stage, input, frames) on the PC (for
  scripted runs and pictures) and on the 3DS; `platform/3ds` and `platform/host` hold the GPU and
  sound players.

Split out of [flixel-3ds](../flixel-3ds) on 2026-11-27 (as "as2c"); flixel-3ds keeps the hand ports on its
hand-written C Flixel.

* Rules for AI agents: [AGENTS.md](AGENTS.md)
* How to port a game: [docs/PORTING_GUIDE.md](docs/PORTING_GUIDE.md)
* Plan and history: [docs/AS2C_GENERAL_PLAN.md](docs/AS2C_GENERAL_PLAN.md)

```
python tools/all_games.py check sync build deploy
```
translates every Flixel game in the folders next to this one (`../<name>`), tests each on the
PC, builds the .3dsx files and puts them on the Azahar emulator's SD card. `python tools/all_games.py cia` then
makes the .cia files for the HOME menu.

Each game is a repository of its own in the organization, with a copy of this engine, its C and its converted assets: it builds
without this folder. `sync` writes that copy; the workflow **Sync games** does it for every game of `games.txt` when a version
tag is pushed here ([guide, section 5.2](docs/PORTING_GUIDE.md#52-the-games-own-repository)).
