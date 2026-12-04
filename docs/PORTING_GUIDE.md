# Porting a Flixel (Flash / ActionScript 3) game to the Nintendo 3DS with FlashPorter

Read this file from top to bottom before you touch anything. Follow the steps in order.

The method is **translation, not rewriting**: the game's untouched ActionScript is translated line by
line TOGETHER WITH ITS OWN FLIXEL (1.x, 2.35, 2.55 or a changed copy) into C by `tools/as2c`.
`flash.*` (the Flash Player API) comes from `tools/as2c/lib` (AS3) and `flash/` (C). No game code is
written by hand: a wrong result is fixed in the translator, the runtime or the Flash layer, for every
game at once.

---

## 1. The folders

```
flashporter/           THE TRANSLATOR AND ITS RUNTIME. The only place where engine files are edited.
  tools/as2c/          the ActionScript -> C translator (README.md there), its tests (tests/)
  tools/as2c/lib/      flash.* written in AS3 (display list, events, text, sound, filters)
  tools/as2c/lib_native/  AS3 declarations of C functions that the library calls
  tools/flixel_src/    the official Flixel 2.55, for games written against it without a copy of their own
  as3/                 the AS3 language runtime (Array, String, Object, XML, the memory collector)
  flash/               flash.* in C (BitmapData, Matrix, text, sound) + the GPU display list
  platform/flash/      the Flash Player's part: stage, input, frames (flash_port.c), PC and 3DS main
  platform/3ds/        the 3DS player of the display list (gpu.c), sound (media.c)
  platform/host/       the PC runner's sound, profiler and stack roots
  tools/               port.py (one game), all_games.py (every game), Azahar helpers
  docs/                this guide, the plan (AS2C_GENERAL_PLAN.md)
  audit/               dated audit records and their evidence

<game>-3ds/            ONE GAME, next to flashporter.
  original/            the original .as files and assets (never edit)
  original_swf/        the published SWF decompiled again (FFDec): scripts/ is what gets translated
  port.json            name, title, settings (section 2)
  tests/               test scripts (play_translated.txt, scenarios/), approved pictures (golden/)
  translated/          everything the build writes: game/gen (the C), romfs, out (pictures)
  build/translated/    object files, the PC runner
  release/<name>-tr.3dsx   the 3DS program
```

A game folder may also hold a hand port of the game (`game/`, its own engine copy, `release/<name>.3dsx`):
that belongs to `../flixel-3ds`. FlashPorter never changes it; it only reads its control table and its approved
pictures when port.json has none of its own (sections 3 and 4).

---

## 2. A new game

1. Make the folder `../<name>-3ds` with the original in `original/` (sources and assets) and, when the
   published SWF differs from the sources, the SWF decompiled with FFDec into `original_swf/`
   (mistake 8).
2. Write `port.json`:

```json
{
  "name": "mygame",
  "title": "My Game",
  "author": "...",
  "asset_root": "original/src",
  "translated": {}
}
```

`asset_root` is the folder the `[Embed(source="...")]` paths start from. Settings of
`"translated"` (all optional):

| key | meaning |
|---|---|
| `src` | the ActionScript to translate (default `original_swf/scripts`, else `asset_root`) |
| `flixel` | the game's own Flixel folder (default: the folder of its `FlxG.as`, else `tools/flixel_src/2.55`) |
| `document` | `{"class", "width", "height", "color", "frameRate"}` when the sources have no `[SWF(...)]` |
| `keys` | the controls (section 3) |
| `focus` | the top-screen window for a stage larger than 400x240 (section 3) |
| `skip` | regular expressions of source files to leave out |
| `keep` | classes reached only by a name made at run time (`gen_report.txt` lists such lookups) |
| `trace` | C function names that log every top-level statement to runtime.log (a slow or hanging line; take it out afterwards) |
| `like_native` | the scenario pictures must match `tests/golden` (section 4) |

Unless port.json says `"flixel_mode": "translated"`, the program is `<name>-tr.3dsx` with its own SD
folder `sdmc:/3ds/<name>-tr`, so it can sit beside a hand port of the same game.

3. Run, in the flashporter folder:

```
python tools/port.py --game ../mygame-3ds doctor     (compilers and tools)
python tools/port.py --game ../mygame-3ds check      (translate, convert assets, PC build, scripted run)
```

`gen` writes `translated/game/gen/gen_report.txt`: every `AS2C_TODO` (a place the tool could not
translate), every class left out and every run-time class lookup. 0 TODOs is the goal.

---

## 3. Controls and screens

The game is a Flash program on a 400x240 top screen (the stage scaled to fit, or a 1:1 window of it).
The console buttons become Flash key events; the stylus on the lower screen is the mouse.

**A portrait game over both screens.** `"screens": "tall"` in port.json's `translated`: the stage (at most 400x480) is shown 1:1,
its last 240 rows on the lower screen and the rest above (The Blocks Cometh, 320x480: half its size before). The stylus is the
mouse in the lower part; a button in the upper part needs a key. 3D is only in the upper part: keep what moves between the
screens at depth 0.

**No mouse pointer.** A console has no mouse: never make the player steer a pointer with the Circle Pad.

* The lower screen shows the stage again; the stylus points at what it shows (MouseEvent). A game that
  is played with the mouse (drag, draw, aim, click buttons) is played there.
* **The stylus as a mouse** (`platform/common/pen.h`): a touch first moves the mouse there for one frame (over, with Flash's
  mouseOver / rollOver events), then presses it. Between touches the mouse stays where the stylus was, so a tool tip can still
  be read. `"touch": {"click_on_release": ["EscapeState"]}` in port.json's `translated`: while FlxG.state is one of these
  classes (`"*"`: always) a touch is only OVER things and the click comes when it ends; slide off to change your mind. For
  menus that show a price or a tip under the mouse and act on `justPressed` (Fear Less!'s upgrades were bought before the
  price could be read). Not where the player draws, drags or holds the button.
* The mouse arrow is never drawn (the game goes on believing that it is: FlxButton needs `FlxG.mouse.visible`). A cursor
  picture of the game's own is shown while something touches the screen; `"touch": {"cursor": false}` hides it too.
* `"keys"` in port.json: a list of `[button, key code, state, label]`. Buttons: A B X Y L R UP DOWN LEFT
  RIGHT START SELECT, TOUCH (a touch of a lower screen the game draws itself) (the D-pad and the Circle Pad are the same). The key code is a Flash key code
  (`flash.ui.Keyboard`), or 65536 for the mouse button at the pointer. `state` (or null): the line only
  counts while `FlxG.state` is of that class. `label` with 65536: the mouse is put on the middle of the
  Flixel button with that text while the console button is down ("click to start", menu buttons).
* Without `"keys"`: the hand port's table (`game/port.c`) when there is one, else the default (D-pad ->
  arrows, A -> X, B -> C, X -> Z, Y -> SPACE, L -> SHIFT, R -> CONTROL, SELECT -> ESCAPE, START -> ENTER).
  START always also gives SPACE and ENTER when the table does not use it (a title screen's "press space").
* `"focus": {"state": "PlayState", "object": "player", "dy": 0}`: a stage larger than 400x240 is shown
  1:1 (sharp pixels) through a window that keeps `FlxG.state.player` in view while the state is a
  `PlayState`; `dy` moves the point down. Without it the whole stage is scaled down.

---

## 4. Test on the PC (every time you change something)

```
python tools/port.py --game ../mygame-3ds check
```

It translates the game, converts the assets, builds the PC runner, plays the test script and writes
pictures to `translated/out/`. **Open the pictures and look at them.** "CHECK OK" only means it did
not crash. `check` also fails on "uncaught error in an event listener" (mistake 20), runs the game under
collector stress, and runs every scenario.

* The test script is `tests/play_translated.txt`, else `tests/play.txt`, or `--script`. Lines:
  `<frame> btn A down`, `<frame> btn A up`, `<frame> touch X Y`, `<frame> touch up`; the full list is in
  `platform/common/script.h`. Make the script start the game and press every important button.
* `check` plays the game WITHOUT its `port/` overrides. For menus that `port/` moved to the lower screen write
  `tests/plays/<name>/play.txt` (the same lines, `random 1` first): `check` plays those with the overrides.
* Scenarios: `tests/scenarios/<name>.txt`, a test script with `# freeze N` (the frame to check). With an
  approved picture `tests/golden/<name>_top.png` the top picture is compared with it; a difference fails
  `check` only with `"like_native": true` (a hand port may frame its screen differently).
* Crash or strange behaviour: `python tools/port.py --game ../mygame-3ds debug` (address sanitizer: the
  file and line of the bad memory access; read the first stack lines in `translated/game/gen`).
* The PC runner itself: `build/translated/<name>_host.exe --assets translated/romfs --out <folder>
  --frames N` with `--cpu 1` (the CPU drawing instead of the GPU path), `--tree N` (the display list at
  frame N), `--profile 1`, `--gc-stress N`.

---

## 5. Build for the 3DS and test in the emulator

```
python tools/port.py --game ../mygame-3ds build
python tools/port.py --game ../mygame-3ds deploy
python tools/port.py --game ../mygame-3ds azahar
```

The emulator picture goes to `translated/out/azahar.png`, the log to
`%APPDATA%/Azahar/sdmc/3ds/<name>-tr/runtime.log`. `azahar` uses the same test script as `check`
(or `--script`); `--freeze N` stops at that frame, `--stall S` stops a hang. It sets aside the game's
`*.sol*` save files and restores them afterwards; with `--keep-saves` the run uses them.

For gameplay speed, measure normal play or set `realtime 1` in a test script: a standard test advances
one Flash frame per screen frame with a fixed game clock (reproducible pictures, not speed). Compare
`flash fps` with the stage's frame rate, read `screen fps` separately, and look at the frame peaks even
when the average is near the target. Record start-up and in-game windows separately.
A large `gpu play` / `render`: the line `gpu play ms/screen frame` shows how much of `render` is the CPU
waiting for the GPU (queue restarts: only a frame that nearly fills the vertex or command buffer, normally 0); the rest is the CPU writing the draws. `gpu_prof 1` in the test script
adds a line `gpu play CPU` with that CPU time by eye (left, right with 3D) and kind (`strips`: images with
a DisplacementMapFilter's strips, `surface`: draws into GPU surfaces, `upload`, `switch`: render target
changes); it costs about 1 ms a frame itself. `slider V` runs the same script with the 3D slider at V.
[Timing fields and limits](../audit/PERFORMANCE_FINDINGS.md#2-log-alanlarını-doğru-okumak)

| the log says | meaning | fix |
|---|---|---|
| `game` is large | the game's own logic is slow | profile it (mistake 15), look for a loop that runs too often |
| `gpu` is large, `cmds` in the thousands | too many separate draws | in the Flash layer: merge draws, keep static pictures |
| `surfaces: missing` or `not made` is not 0 | video memory is full | read the `linear N KB free` line (mistake 16) |
| `upload` is more than 0 KB every frame | a picture is changed on the CPU every frame | find who writes it; the GPU path should record it |
| no `fps` lines at all | the program hangs or crashed | compare with `port.py debug` on the PC |
| `startup (ms):` has a large step | that start-up step is slow (mistake 6) | e.g. `game`: the game loads too much in `create` |
| `OUT OF MEMORY` | the heap (~100 MB) is full or too broken up | read the `memory:` lines before it and `census.txt` (section 7) |
| the console closes the game at once, no `runtime.log` at all, a Luma dump with `ifsr` 2 and the pc in `svcBreak` | the heaps did not fit: the console gives at most 96 MB to the heap, Azahar more (2026-12-04) | `__wrap___system_allocateHeaps` in `platform/flash/main_3ds.c`: what does not fit goes to the linear heap |
| `SLOW CARD` | the card needs seconds for every new file (12.6 s on a person's console; probably nearly full): no play is recorded, the log is written rarely | free room on the card, or format it again |
| `sound: ... failed` grows, or a sound is `off` | no free voice / NDSP channel (a stereo sound takes two of 24), or a missing file | the `sound:` line names what plays |
| `linear N KB free` is low (under ~1 MB) | GPU memory (textures, surfaces) is nearly full | the same line lists the largest textures (mistake 16) |

### 5.1 What a person played: recordings, problems, tests

A play leaves in `plays/<number>/`: `play.txt` (the recording), the `.sol` files it began with, the log files (moved
there when the game starts the next time; until then they are in the data folder) and, when something went wrong,
`problem.txt` with a line for each thing and its frame: `crash`, `error` (an AS3 error nobody caught), `memory`, `stuck`
(no new frame for 6 s) or `marked`: the player pressed L + R + SELECT because something looked or sounded wrong. The
last 5 plays are kept, and 10 older ones with a problem.

```
python tools/plays.py --game ../mygame-3ds list                    (--sd E:\ for a console's card)
python tools/plays.py --game ../mygame-3ds replay 12               on the PC
python tools/plays.py --game ../mygame-3ds replay 12 --until 4310  the picture the player marked
python tools/plays.py --game ../mygame-3ds replay 12 --azahar      in the emulator
python tools/plays.py --game ../mygame-3ds keep 12 death_loop      -> tests/plays/death_loop
```

`replay` says whether each problem happened again, and whether the game went the same way: once a second the recording
has a number for the state (the random numbers taken, Flixel's state class), and the first frame where it differs is
told. A build with other game code may go another way; the PC does not have the console's memory, sound or GPU, so a
problem of those may need `--azahar` or the console. `check` plays everything in `tests/plays` again: no crash and no
error nobody caught (`# expect-uncaught <text>` in its play.txt names one that Flash throws too).

Recording and logging cost the game nothing it can notice: they are copied into memory, and a thread of their own
writes them to the card (`platform/3ds/asynclog.c`). When a person plays, the speed lines come every 600 frames instead
of 60 and every slow frame still has its own. To test the recording itself: `record 1` in a test script records that
run, `PORT_CFLAGS="-DPORT_FAIL_AT=400 -DPORT_FAIL=2"` ends it with an abort (1: an undefined instruction, 3: a hang, 4: left as with START + SELECT).

Never close an Azahar window that you did not start.

```
python tools/all_games.py check build deploy
```

does the same for every game next to flashporter (a folder with port.json and a Flixel game's ActionScript).
Run it after every change here: every game must pass.

Four games at a time (`--jobs N`), the biggest first: 8 minutes for 23 games after an engine change (2026-12-04; one after the
other, with the PC program compiled file by file, the checks alone were 24). Both programs are compiled in parallel, and only the
files whose content, headers or flags changed (`build/translated/*/objects.json`, port.py `compile_changed`).

---

## 6. Record how far you got

`port.json` -> `status.level`, one of (in this order): `translated`, `host_built`,
`host_pictures_checked`, `3ds_built`, `emulator_booted`, `emulator_played`, `hardware_checked`. Only
write a level you really reached. Put what is not verified into `status.notes`.

---

## 7. When the output is wrong

* Never edit `translated/` (the generated C): fix the translator (`tools/as2c`), the runtime (`as3/`),
  the Flash layer (`flash/`, `tools/as2c/lib`, `lib_native`) or the platform (`platform/`), and run it
  again. Never a rule for one game.
* A translator bug gets a new small test in `tools/as2c/tests/cases` FIRST (it fails before the fix);
  then `python tools/as2c/tests/run_tests.py` (all must pass) and `tools/all_games.py check build deploy`.
* A deviation from Flash needs an `ADAPTATION:` comment with the reason.
* Run the same tests in Azahar, not only on the PC (`run_tests.py --3ds`): the PC has gigabytes of
  memory, the 3DS about 100 MB.
* `tools/azahar_shot.ps1` accepts `-Unthrottled`, `-DoneText "..."` (stop when the log has that line)
  and `-StallSeconds N` (stop when the log stops growing), for reproducible frame and trace tests.
* Memory: translated code runs on the collector (as3/as3gc.c), INCREMENTAL (the marking is spread over
  frames). Any C code that stores a pointer into a collector block goes through the write barrier
  (`AS3_WB`, `as3_wb_ptr`, `as3_wb_any`, LIST_PUT); `tools/all_games.py` with `AS3_GC_VERIFY=1
  AS3_GC_STRESS=10` checks the barrier in every game. A pointer to an `as3_alloc` block is kept only in
  another such block, a global or a local variable (never in `malloc` memory); a reference that must
  not keep a block alive is stored with `AS3_HIDE`. To find what keeps memory alive:
  `as3_gc_why_alive(&SomeClass_class, NULL)`; bytes per source line: `PORT_CFLAGS=-DAS3_ALLOC_STATS`
  (`as3_alloc_report`). A crash or hang inside `malloc` on the console only (memory corruption): build
  with `PORT_CFLAGS="-DAS3_GC_CHECK -DAS3_ALLOC_STATS"` and read the `GC ERROR` lines in `runtime.log`
  (tools/as2c/README.md, "How to find memory corruption on the console").
* Assets are converted at build time (tools/port.py): pictures of up to 256 colours as palette files
  (loaded packed), every picture deflated (as3/bytes.c inflates it), sounds as DSP-ADPCM `.dsp` files at
  the DSP's own 32728 Hz, stereo kept (tools/dspadpcm; the console's DSP decodes them).
* A game that computes its music from sound modules (.mod data, a player class of its own): `port.py assets` lets that
  player compute each song once in the PC program (`--songs`) and keeps it as `romfs/_made/music/<CRC-32>.dsp`. as2c
  knows the players by their shape (`tools/as2c/players.py`; add another library there, never a game). Without a PC
  compiler or ffmpeg the game computes its songs on the console, which works but stands still meanwhile.
* `PORT_JOBS=4` limits how many compilers run at once (tests too), for work beside a build.

### 7.1 Replacing a generated function for one game (port/ overrides)

When a game needs a change that is not Flash behaviour and not a bug of the tools (3DS controls, the
lower screen, a menu that has no sense without a mouse, a performance shortcut for one game), it may
replace whole functions of its generated C, in its own folder. The fix belongs to the tools whenever it
would be right for every game: an override is the exception, and small.

    <game>/port/common/MenuState.c   in the 3DS build and the PC build
    <game>/port/3ds/MenuState.c      in the 3DS build only
    <game>/port/pc/MenuState.c       in the PC build only (port.py host / run / debug)

The file is matched to `translated/game/gen/MenuState.c` by name. Each function it defines replaces the
generated function of that name; every other function comes from the generated file. A function in
both port/common and port/3ds is taken from port/3ds. The file may also have `#include` lines and new
`static` helpers (functions, prototypes, variables); it is compiled inside the generated file, so it
sees that file's own static functions and closures. Write includes as `#include "game/game.h"` or with
a path next to the override file.

    /* as2c-base: 9e036209acb0 */
    void PlayState_create(PlayState *self)
    {
        AS3_SELF(self);
        FlxGroup_add((FlxGroup *)self, (FlxBasic *)FlxText_new(0, 0, 100, "Hello, 3DS!", true));
    }

The signature must be the generated one, exactly. `as2c-base` is the hash of the generated function the
override was written against: when as2c writes that function differently later (a fix of the
translator, a changed game), the build stops and names it. Look at the new generated function, carry its
change into the override, then `python tools/port.py --game ../<game> override-accept` (it writes the
current hashes; also the first time). A file without a generated file of its name, a function that is
not in it (and not static), a different signature, a function twice, an old hash, anything other than
functions / includes / static helpers: an error, also for a platform that is not being built.

`check` and the translator tests build the plain generated C (the overrides are only checked there);
the merged files are written to `build/translated/port/<platform>/` with `#line` directives, so compiler
errors name the override's own lines. `translated/` and the AS3 sources stay as they are.

### 7.2 A lower screen and 3D depth of the game's own

`port/common/PortHooks.c` replaces the default hooks (`platform/flash/port_hooks.h`), with the game's types at hand:

* `PortHooks_drawBottom(dst)` draws the lower screen (320 x 240) with `PortHooks_rect / _text / _bar`; false = the stage as
  usual. `PortHooks_touchArea(x, y, w, h, label)`: a touch there is a click on the Flixel button with that text;
  `PortHooks_buttons(...)` makes every Flixel button of the state a big touch button. A touch elsewhere is the key `TOUCH`.
* No button and no menu stays on the upper screen: the drawings are to be seen there. Three ways to bring one down:
  1. own big buttons: `PortHooks_button` (or `_touchArea` with a label that begins with `#`), then call the game's own function or
     hold its key with `PortHooks_key(code)` (`snailiad-3ds`: every menu; `robotwantskitty-3ds`);
  2. the game's own sprites: while they are drawn, put `PortHooks_canvas(w, h)` in the place of the camera's buffer, show
     `PortHooks_canvasPicture()` below, and let the stylus be the mouse in it with `PortHooks_touchStage` (`anodyne-3ds`, `levelup-3ds`);
  3. `PortHooks_view(x, y, w, h)`: the upper screen shows only the part of the stage without the panel (`pathfinding-3ds`).
  Use the game's OWN look: its pictures, frames, fonts, colours and cursors (`FlxG_addBitmap` gives an embedded picture; look at the
  original menu first: the plain `<name>-tr_host.exe` shows it). `PortHooks_button` is for demos that have no look of their own.
  A map is readable: it follows the player and can be pulled and made larger (`PortHooks_map`, `MapView_zoom`).
  A picture the game itself asks for MIRRORED (`loadGraphic(x, true, true ..)`) gets a key of your own: `FlxG_addBitmap(x, false, false,
  "port x")`. Some Flixel versions give null for the mirrored picture when only the plain one is in the cache: Snailiad fell at the start
  of its story, from empty saves only. So play the lower screen from empty saves too (`tests/plays/lower_screen`).
  No speed code here: what makes a game faster goes into the engine, for every game.
  Also: `PortHooks_picture`, `PortHooks_textBox` (lines split between words), `PortHooks_start` (a title that waits for a click). An
  action that changes the menu is done after all of it is drawn, else one half picture is seen. At most 64 areas for one picture.
* `PortHooks_layer(object, &depth)` (Flixel 2.5) is asked before each sprite, text, button and tile map is drawn: -1 out of the
  screen, 0 on it, +1 far away; return false for what the lower screen shows already. Nothing else is needed: the engine wraps
  Flixel's draw functions (`platform/flash/flixel25/`). Rules: the left eye is the original picture; what is drawn over another
  thing is never behind it.

Look at `ezplatformer-3ds/port/common/PortHooks.c` (short) and `flxteroids-3ds` (a radar). Other Flixel versions: wrap the draw
function in the game's `port/` (`fearless-3ds/port/common/FlxSprite.c`). Check both eyes on the PC:
`<name>-tr_host_port.exe --assets romfs --out DIR --frames 1001 --png-every 100 --stereo 8 --script play.txt` writes
`frame_N_top.png`, `frame_N_right.png` and `frame_N_bottom.png`.

### 7.3 3D for a game seen from above, and for one picture

Layers are enough for a game seen from the side. Seen from above, floor, walls, trees and people are in one map or one layer:
with one depth for each layer a tree is a sticker on the floor. Two general parts of the engine, `anodyne-3ds/port` is the example:

* **The map in relief** (`platform/common/relief.h`, `Relief_draw`): every pixel of a tile has a height 0 .. 7. It needs any tile
  map (a callback gives the tile at a place), its sheet and a table of heights. The heights may be written by hand or made by
  `tools/relief.py` from depth maps of all rooms (iw3, Depth Anything V2; the PC only): one picture's depth map is wrong here
  and there, hundreds of rooms vote about the same tile. The game's own script gives the rooms and says what is floor, water
  and a hole (`anodyne-3ds/port/make_heights.py`).
* **What stands on it** (`Stereo_stand(ground, rise, nearest)` .. `Stereo_lie()` around the draw call, inside `Stereo_enter`): the
  feet have the depth of the ground, the head is nearer. `ground` is the row of the GROUND under the sprite, not of its
  feet: who jumps or flies comes nearer as a whole, the shadow stays on the floor. What lies flat needs nothing.

**One picture in relief** (`Relief_picture` in `platform/common/relief.h`, any kind of game): a large painted picture, or the
frames of an animation, has a depth 0 (far) .. 7 (near) for every pixel. Examples: `snailiad-3ds/port` (the story, the endings),
`fearless-3ds/port` (the title's forest and house, the good end), and the shortest ones: `blockscometh-3ds/port` (title, credits),
`levelup-3ds/port` (the story), `robotwantskitty-3ds/port` (the end), `kingdomgen-3ds/port` and `anodyne-3ds/port` (the titles).

1. `port/make_depth.py` gives iw3 the picture as the game shows it, with what lies behind it, and makes the table:
   `relief.picture_levels(frames, depths)` cuts the soft depth map along the lines of the drawing. Look at
   `relief.show_levels(...)` before you go on: a wrong step is easier to see there than in the game. For pictures that need
   nothing special `relief.picture_table(...)` does all of it. Its `flat` is for signs and letters: one depth, or the letters
   bend. A drawing with smooth edges (not pixel art) needs `least=7, rim=2`, or its outlines leave rows of dots behind.
2. In `port/common`, around the sprite's own draw: `Relief_picture(table, name, frame, w, h, shift)`, the draw, `Stereo_lie()`.
   `shift[8]` is the shift of each step in pixels with the slider at its end, the farthest first, at most 8.
3. The left eye is the game's own draw. The right eye gets a picture of its own, made once for each frame and kept (eight of
   them): fades, colours and scale work. The sprite's frame must have the size w x h; another size is drawn flat.
4. What is drawn over the picture must be nearer than its nearest step, what is drawn under it farther than its farthest.
5. A dark thing in a dark scene sinks into what is behind it (Fear Less!'s monster over the bed: only its head came out).
   Cut it out, show it to the model `relief.alone(frame, mask, tones)` in lighter greys, and give it steps of its own with
   `relief.things_levels(frames, [(masks, depths, farthest, nearest), ...])`: walls, monster, bed.

It is for large pictures with painted depth. A sprite of 30 pixels has none that the model can see; flat silhouettes neither
(the strips of forest in Fear Less!'s run): their layers are enough.

Where the depth maps do not help (tried 2026-12-04 with two pictures of 12 games): seen from the side the model finds the layers
that `port/` has already (KingdomGen, LevelUp, Snailiad, Canabalt); flat colours and thin bricks on black give it nothing
(Mode, EZPlatformer, Pathfinding, Robot Wants Kitty). It sees large painted pictures well: Snailiad's story, Fear Less!'s title (one picture in relief).

Proof for all: the LEFT eye is the picture without 3D, pixel for pixel (compare `frame_N_top.png` with and without `--stereo 8`).

---

## 8. Mistakes that already happened (do not repeat them)

1. **Tiny numbers.** The 3DS CPU turns numbers smaller than 2.3e-308 into 0 (`Number.MIN_VALUE` is such
   a number). A fade never started because of it. Works on the PC, fails on the 3DS.
2. **Drawing with the CPU is far too slow on the 3DS.** Everything goes through the GPU display list
   (`flash/gpu.h`): a camera picture is recorded, not drawn pixel by pixel. A Flash layer change that
   reads a recorded picture back to the CPU costs a full copy.
3. **Shell scripts eat backslashes.** When you generate C code from a shell command, `\n` inside a C
   string can turn into a real line break. Write files with an editor/tool that does not interpret the
   text. A hook (`.claude/hooks/no_heredoc_backslash.py`) refuses such commands.
4. **Render targets.** In `platform/3ds/gpu.c`, textures the GPU draws into are created before
   `C3D_FrameBegin`, and the target is switched as rarely as possible. Switching it for every command
   hangs the console.
5. **Fast on the PC is not fast on the console.** The 3DS CPU is about 50 times slower. A loop that
   looks harmless (a string helper that measures the whole text each call) took 59 s at Anodyne's
   start-up and 0.1 s on the PC. Always read `runtime.log` after the first Azahar run.
6. **Start-up time on the console.** `runtime.log` has a `startup (ms):` line. Azahar reads the SD card
   much faster than a real 3DS, so compare with a log from the console (2026-11-14, real New 3DS:
   0.3-0.7 s from `main()` to the first picture; the rest of the wait is the Homebrew Launcher).
7. **Azahar does not crash where the console does.** A NULL pointer or a write past an array only gives
   a line "unmapped Read32/Write32 @ address at PC x" in Azahar's own log; the game goes on. On the
   real 3DS Luma3DS stops with a crash screen. Read Azahar's log before saying a game works. A Luma3DS
   `crash_dump_*.dmp` from a real console: the faulting address is the `far` register, the code around
   `pc` is in the dump (mistake 13 shows how it was read).
8. **The published game can differ from its source.** Kingdom's shipped SWF has `t > HURT_COOLDOWN`
   where the source says `t <` (farmers never finished walls). Translate the decompiled SWF
   (`original_swf/scripts`, the default) when it exists.
9. **Video memory is NOT empty on the real console.** Azahar starts with zeros. The Homebrew Launcher's
   "Loading..." list showed through the lower screen on the console: a depth buffer still held the
   launcher's values and threw our pixels away. Now the screens have no depth buffer, depth test off,
   and every screen starts black (platform/3ds/screen3ds.h). Azahar CANNOT show this kind of bug: it
   needs a check on a real 3DS. A surface falls back to linear memory when VRAM is full (runtime.log
   says so).
10. **A test that only checks crashes misses missing pictures.** The tiles of tilemapdemo and
    replaydemo were gone and a scan said "passed" (its log even said `not made 21300`). Compare
    pictures: the 3DS top screen with the PC's at the same frame (`tools/compare_pictures.py azahar`),
    and with approved ones (`tests/golden`).
11. **Test tools can be wrong too.** `azahar_shot.ps1 -DoneText` read the PREVIOUS run's runtime.log
    and stopped the next run at once: every second run looked like a hang. When a failure alternates
    exactly between runs, suspect what one run leaves for the next.
12. **The PC build is not proof of correctness, only of sameness.** tilemapdemo's map was drawn 1 px up
    and left on the PC AND the 3DS (`copyPixels` floored the destination point; Flash cuts it toward
    zero, and Flixel's +-0.0000001 nudge relies on that), so "3DS = PC" and the approved pictures both
    said "fine". It was found only against an independent reference (Flixel's autoTile written again in
    Python). Test T_Pixels now checks the rule. When a player says "this looks wrong", build such a
    reference instead of trusting PC = 3DS.
13. **A test program that crashes only on the real 3DS: check its files first.** The as2c tests crashed
    on a real console in T_Path (Luma crash dump: `pc` in `T_Path_show`, `far` 4, `r0` 0); in Azahar all
    passed. The test pictures were only on the emulator's SD card, so the tile map had no tiles,
    `findPath` returned null and `show(null)` read address 4. Now the test .3dsx carries its files in
    romfs. How the dump was read: header 0x28 bytes, then 23 registers (r0-r12, sp, lr, pc, cpsr, dfsr,
    ifsr, far, ...), then the code that ENDS at `pc`; the code bytes were found in the newest .elf.
14. **The MSVC build does not see a missing prototype.** `gpu.c` called
    `BitmapData_applyColorMatrixFilter` without including `filters.h`: the PC built, gcc for the 3DS
    stopped. `run_tests.py` also compiles every engine and generated file with devkitARM ("3ds compile").
15. **A profiler that stops the console changes the game's clock.** `tools/azahar_profile.py` stops
    Azahar ~100 times a second; the game counts that time, so the frames inside the sampling window look
    5-10 times slower in runtime.log. Use the profile for SHARES of the time only.
16. **GPU memory runs out separately from the heap.** A game has a 16 MB linear heap (GPU-visible:
    textures, sounds up to 512 KB, stream buffers; platform/flash/main_3ds.c) beside the ~100 MB heap,
    and 6 MB of VRAM for render targets. Snailiad had 100 KB of it left although the heap was fine: a
    hidden 800x480 picture kept in a static held a 2 MB texture. Textures not drawn for 300 frames are
    freed (platform/3ds/gpu.c sweep_idle), and a large picture is cut into power-of-two pages.
17. **Colour matrices on the 3DS GPU: DOT3 adds up r, g, b only.** Kingdom's night colour (a colour
    matrix on the camera picture) is a command, `GPUCMD_MATRIX`, at its place in the list; the PC plays
    it with the CPU filter, the 3DS with one DOT3 pass per colour channel (platform/3ds/gpu.c
    `color_matrix`). The matrix's offset put into the alpha of `GPU_DOT3_RGBA` was lost (that function
    sums r, g, b only): the night was brighter than the day.
18. **Do not try to reproduce a player's bug by playing again: replay their recording.** A translated game run
    without a test script keeps its last plays in `sdmc:/3ds/<game>/plays/<number>/`: the input and clock of
    every frame, the random seed, the time of day, the save files it began with, and `problem.txt` when
    something went wrong (section 5.1). `python tools/plays.py --game ../x-3ds list | replay N | keep N name`.
    Snailiad's death loop and its out-of-memory at frame ~1800 were both found this way in minutes.
19. **A save that is written is not yet a save that loads.** Snailiad's build wrote its save for days,
    but the save held a ByteArray that the runtime stored as an empty object: the title never offered
    LOAD GAME. Test the whole way: save, quit, start again, load. (`SharedObject.flush()` goes
    through NativeFile.writeData: the first write of each file happens at once and can fail with Error #2130; later ones wait in
    memory, the newest text per file, and a thread of their own writes them on the 3DS, so a game that saves 30 times in one frame
    does not stand still. Reading the file, sleep, HOME, the end and a crash all wait for what is not written yet.)
20. **"Buttons do nothing" can be an error in a listener, every frame.** In Fear Less! no button of the
    results screen worked: an uncaught TypeError stopped the frame's listener before the buttons ran,
    every frame; Flash Player goes on, so the only sign was one stderr line. The cause was in the
    translator (a method taken as a value was bound to the class's own function, not the override;
    T_MethodValue). `port.py check` now fails on "uncaught error in an event listener"; find the place
    with `AS3_TRACE_THROWS=2` and `port.py debug` (`--opt`: the optimized code).
21. **The address sanitizer build is not the game's memory system.** Under ASan the collector has no
    small-block pool and no lazy sweep. SplitScreen, Kingdom and Anodyne crashed in the normal PC build
    and ran clean under ASan: a dead BitmapData waited in its unswept pool chunk while the pixels it
    pointed to were already freed. C code that keeps its own list of collector objects asks
    `as3_gc_doomed(p)` before touching what `p` points to. run_tests.py has a `pool` line (a build
    without ASan) for such bugs.
22. **Free memory is not room: read the heap map.** Snailiad's NEW GAME during a loaded game ran out with
    17-34 MB free: no hole of 1-1.9 MB (a tilemap's `_rects`, a collector list). At an OUT OF MEMORY the
    3DS runtime.log now has the heap map (`platform/flash/main_3ds.c` heap_map): the holes by size, the
    largest ones with what is beside them (P pool, B large block, ? other C memory) and a picture of the
    heap. It showed the pool's 256 KB superblocks cut into every hole the large blocks left. Since then
    the heap is TWO-ENDED (`as3.h as3_gc_heap_region`): superblocks from the top down, malloc from the
    bottom up, newlib's limit (`fake_heap_end`) moved with the pool (test `@heap_region`). The nursery
    does not help here: nothing moves, it only frees young blocks sooner. The collector's own lists grow
    through `gc_table_grow` (the reserve, then a 1 MB table reserve, then a logged OUT OF MEMORY),
    never a silent `abort()` (`@gc_table_reserve`).
23. **E4X `==` compares text, not numbers.** `<flag>true</flag> == true` is true in Flash (ECMA-357
    11.5.1: XML with simple content and any other value compare as strings; XML and XML, XMLList and
    XMLList by content). The runtime compared numbers, NaN == 1: Snailiad read every flag of its save as
    false (a picked-up weapon was gone after a restart) and Anodyne's `xml.@alive == true` too.
    `as3rt.c any_eq` / `e4x_eq`, attributes in `emit.py` (kind "attr"); tests T_XmlEqualsBool,
    T_XmlEqualsE4X. Identity is `===`.
24. **The GPU's two memories run short without an error.** Linear memory (16 MB: textures, short sounds,
    stream buffers): a texture without room was simply not drawn. `platform/3ds/gpu.c` linear_give now
    gives back idle textures, then sounds that are not playing, and tries again; room in holes is put
    together (linear_compact); what still fails is `LINEAR MEMORY FULL` in runtime.log. Video memory
    (6 MB, render targets): a surface not used for 30 frames is parked in linear memory when another one
    finds no room (surfaces_prepare). The memory lines of runtime.log count all of these. To try them:
    `PORT_CFLAGS=-DPORT_LINEAR_HEAP_KB=7168`, `-DPORT_VRAM_TAKE_KB=640`, `-DPARK_TEST=1` (parks all the
    time: the pictures must stay the same). Less memory than one frame draws cannot be helped.
25. **The collector scans its own variables.** A global that holds a block's address keeps the block alive:
    `largeLo`, the start of the lowest large block, pinned that block and all it pointed to for ever.
    Keep a header's address (never the payload's), or empty the entry (`region_unlist`). Found by
    `@heap_region`.
26. **One long frame: profile it whole.** Sample Azahar until the frame has ENDED (`azahar_profile.py
    --skip 13 --seconds 45`): a window that stopped early blamed the tile map; the mini map's
    `FlxSprite.play` was 57 % of Snailiad's 11 s. `while (i < n) { if (list[i].name == key) ... i++; }` is
    one call now (`emit.py name_search`, `List_seek_site`), and `split` reads short numbers as it goes.
27. **A surface's texture is larger than its bitmap.** Draws past the bitmap's edge stayed in the padding,
    and a smoothed, scaled picture reads half of the next row: one row of KingdomGen had one of two shades
    from run to run. `platform/3ds/gpu.c surface_cmd` clips to the bitmap. When a picture differs between
    two runs of the SAME build, look for memory nobody clears before blaming the change under test.
28. **A picture a game's port/ makes again needs everything the original does after it.** KingdomGen's deep
    water had the scene but not the lights' stamps, the DisplacementMapFilter or PlayState.draw's colour
    matrix. A large rippled surface takes coarser strips (`flash/gpu.h Gpu_rippleStrip`), and a map that
    ends early makes the rest one piece.
29. **A frame is one command list.** Every render target switch ended the list (`C3D_FrameSplit`): one GX
    command each, started through a service call, 32 at most, then the frame had to be ended in the middle
    with the CPU waiting. citro3d writes the frame buffer change (and the write-back of what was drawn) into
    the list by itself: `platform/3ds/gpu.c begin()` only switches. The GPU runs nothing before
    `C3D_FrameEnd`, and that call writes the whole linear heap back: no `C3D_TexFlush` after an upload.
    KingdomGen with 3D: 38 -> 50 fps with the strips written straight into citro2d's vertex buffer
    (`strips_target`, checked against citro2d's own first quad). Not tried on a console yet: if a picture is
    wrong THERE and right in Azahar, build with `PORT_CFLAGS=-DPORT_SPLIT_TARGETS` first.
30. **A bitmap that is written by hand is not "one colour" any more.** `BitmapData_new` marks it `solid`;
    code that fills its pixels through `BitmapData_pixelsNow` must clear that (`pixels_to_replace`,
    `BITMAP_WRITTEN` + `solid = false`). The part unpacked from a palette image kept the mark: a light beam
    became one stretched column as soon as something trusted it (`flash.h BitmapData_rowsUniform`, tests
    `@pack_same`, `@rows_uniform`).
31. **An average of 60 fps can still stutter: read the `slow frame` lines.** Each one has its upload, and
    with `PORT_CFLAGS=-DPROF_EVERY=1` its drawing time by kind. KingdomGen's were the tile map buffer drawn
    anew and uploaded (240 KB), and the ripple map with its strips ten times a second.
32. **A canvas is a GPU surface only once the engine knows it is one.** Until then it is drawn on the CPU and
    uploaded whole, and Flixel makes a new camera buffer at every state (KingdomGen's start: 1.5 s, 0.8 now).
    `flash/gpu.c canvas_early`: a new bitmap that a `Bitmap` shows, of a size that was a canvas before, is one
    at its first draw. `shown`: a big buffer repainted every few frames (a tile map's) is one after two repaints
    (Snailiad: twenty 50 ms frames after each new room). Generated code must be made again for it
    (`port.py gen` or `check`; `build` alone keeps the old `Bitmap.c`).
33. **A minor collection's time is the old blocks and noted places, not the young bytes.** Pathfinding's lists:
    38 ms every 80 frames. `as3gc.c MINOR_WORK_MAX` does it before the work is long; a global table without
    pointers to blocks is taken out of the scan (`as3_gc_skip_root`).
34. **Cull before the work.** Canabalt copies ~1000 tiles a frame that are off the screen; `Gpu_copyOutside`
    drops them with six comparisons (the game part of a frame: 10.4 -> 6.5 ms in Azahar).
35. **`tools/azahar_profile.py` samples can stand on one function for a long time.** Azahar stops only between
    blocks of code and does not model the cache: use its shares to find candidates, then measure the frame itself.
36. **Azahar's pictures depend on the desktop.** With its resolution on "auto" the window's size decides how large it
    draws: after a change of the Windows scale the same build gave other pictures in 19 of 22 games (other smoothing,
    the same content). Compare only pictures made in the same desktop, or run the old engine again (2026-12-03).
37. **What a picture costs the 3DS player is mostly its change of texture.** Small bitmaps lie together in shared
    textures, a wide low tile sheet is folded into one, and a quad like the last one is written straight into
    citro2d's buffer (`platform/3ds/gpu.c` SHARED, `folded`, `quad_again`): Mode with 3D 15 -> 5 ms a frame (Azahar,
    2026-12-03). `gpu_prof 1` in a test script tells the player's time by kind.
38. **A canvas the game reads or writes pixel by pixel stays on the GPU.** What was recorded so far is played in the middle
    of the game's frame, the picture is read back once, and the game's pixels go into the surface as one picture
    (`flash/gpu.c canvas_now`): Anodyne's fade over its title 67 -> 14 ms a frame (Azahar, 2026-12-03). Only while nothing
    was drawn onto the stage picture or a camera view in that frame, and the pixel loop itself stays CPU work. Where that
    is not possible the canvas goes to the CPU for a while and comes back (`quiet_again`). `canvases played early` in
    runtime.log counts it; `is drawn on the CPU again` names a canvas that had to leave.
39. **Video memory (6 MB) that holds nothing.** A render target has no memory for its empty rows (`platform/3ds/gpu.c
    tex_rows`; 400x300 is 608 KB, not 1 MB; the width is still a power of two), the lower screen's picture and the right
    eye's screen are made when a game first uses them. Split Screen 1.0 -> 3.1 MB free. When memory is short a canvas is
    drawn on the CPU: with 2.3 MB taken away Split Screen never reached 55 fps. `PORT_CFLAGS=-DPORT_WHOLE_TARGETS` gives the
    empty rows their memory back, to compare on a console.
40. **The linear heap is 24 MB** (textures, sounds): Fear Less! had 1.8 of 16 left, and every game 38 MB or more of the
    ordinary heap (2026-12-03). A game with much larger objects may want less: `PORT_LINEAR_HEAP_KB`.
41. **3D: look at both edges of the right eye.** The shift of a layer uncovers the picture's edge; the engine fills it
    (`flash/gpu.c stereo_extend`), also in a game's canvas since 2026-12-03: a game's `port/` must not do it as well, a
    translucent layer is then drawn twice there (KingdomGen's haze). Not filled: a layer that is only a little wider than
    the screen and whose outer columns are empty (KingdomGen's water, its own `port/common/FlxSprite.c`). The PC shows the
    right eye: `<name>-tr_host_port.exe ... --stereo 8 --png-every 300` writes `frame_N_right.png`. To add depth to a game:
    a depth for each layer around `FlxSprite_draw` (`fearless-3ds/port/common/FlxSprite.c`); what is drawn over another
    thing is never behind it.
42. **A bitmap of one colour never needs a canvas of its own.** `FlxCamera.fill` copies a helper bitmap over the camera
    picture; it became a surface (video memory, two changes of the render target and a whole picture a frame): Fear Less!
    13.9 -> 8.0 changes a frame with 3D (Azahar, 2026-12-03).
43. **A member read by name is only fast while its place sees one class.** Robot Wants Kitty's state walks 2200 objects twice a
    frame (219 enemies, each with an emitter and 8 particles) and asks each for `exists` by name; three of ten had another class
    than the one before, and each of those was a search by text: a quarter of the frame in Azahar. `as3rt.c siteWays` remembers
    the other classes of a place, `dyn_bool_site` reads a Boolean without an Any: 13.9 -> 10.2 ms of game a frame (2026-12-03).
44. **`x is T` of an untyped x: not everything has a class at its beginning.** A class, a Point and a Rectangle have not.
    `TweenMax.to(SomeClass, ...)` asks `target is TweenCore`: Fear Less!'s BACK buttons crashed (as3rt.h `any_to_inst`).
45. **Press every button of every menu once.** The fault of 44 stood in a game that scripts had played for 5000 frames many
    times: none of them ever went back from a menu.
46. **A picture the PC draws can be wrong where the console's is right.** The PC's player cut turned pictures to an upright box
    (FlxBloom's squares, FlxTeroids' shots): look at a PC picture of every game after a change of `play_image`.
47. **A whole pixel of the game must land on the same pixels of the screen in both directions.** Lines were ragged and small
    letters unreadable on a New 3DS (Canabalt, Hello World, Save Demo), not in Azahar: quads lay on half pixels, and the console's
    rounding is not the emulator's. `platform/3ds/gpu.c middle()` rounds the place of the picture.
48. **60 fps in Azahar is no proof for the console.** The log of a real New 3DS showed about 30 where Azahar had 60: a frame waited
    for a second screen refresh although its picture had been shown (`main_3ds.c end_frame`). Claim a speed only with the log of
    a console; the recordings in `sdmc:/3ds/<name>` bring both its times and the play itself (5.1).
49. **3D: a buffer on the way to the screen is never shifted inside.** A tile map that repaints its buffer now and then had the
    shift twice in those frames: Snailiad trembled while it scrolled (`flash/gpu.c shift_of`, test `@stereo_helper`). And beside the
    tile at the picture's edge comes the same tile, not the next one of the sheet (`tile_extend`, `@stereo_tiles`): the yellow
    and green column of Robot Wants Kitty.
50. **Two maps that make one wall have one depth.** Snailiad's front map hides secret ways and goes on in the back map: with a
    depth of its own a gap opened between them. Look for such pairs before you give a layer a depth.
51. **Much made in one frame fills the memory with dead small blocks.** LevelUp stopped on the console: two frames that compose
    its music made 900 000 small blocks, the pool grew over the place malloc needed, and 4 MB in one piece were not left with
    17 MB free. The collector now runs inside such a frame when little room is left in one piece (`as3/as3gc.c
    burst_without_room`).
52. **What is enlarged is asked from the target, not from the source.** An enlarged text had one dot for each pixel of its glyphs
    and holes between them (Fear Less!'s "loaded 100%" in a sprite of scale 2; `flash/text.c`, test `T_TextGrown`). Look at the
    loading screen too, not only at the game.
53. **A large piece of memory is the first thing that is missing.** LevelUp computes a song of 10 MB: the console stopped on
    "out of memory" with 49 MB free, the largest hole 1 MB. A ByteArray of more than 512 KB is in pages of 256 KB now
    (`as3/bytes.c reserve_pages`; its `data` is NULL then: read it with `As3Bytes_copyOut` / `As3Bytes_get`), and what finds no
    place in the heap goes to linear memory before a collection is forced (`as3/as3gc.c`). Free memory says little: look at the
    largest hole in runtime.log. A measurement on the PC proves nothing here, its memory never has holes.
54. **What takes the original a second may take the console half a minute.** First ask whether the result is always the same:
    then it is made on the PC, by the game's own code (the songs above: 88 ms instead of 16 s in eleven frames, Azahar 2026-12-04).
55. **An untyped local costs a look-up at each use.** as2c gives it a type when all its values show one (`emit.py
    type_null_locals`, `type_value_locals`). A hot loop in `translated/game/gen` that still has `dyn_...` or `Any` in it is work for
    the translator, not for a hand edit.
56. **A tile map's CSV is read as numbers, not as a million pieces.** `row.split(",")` whose pieces the program only reads as
    `uint(a[i])` (int, Number) gives the numbers at once (`emit.py split_numbers`, `as3rt.c as3_split_nums`), and the loop that pushes
    them onto `_data` is one copy (`push_numbers`, `List_pushShorts`): every Flixel's `loadMap`. A pattern that does not fit exactly
    stays as it was. Snailiad's world setup 11.1 -> 5.0 s (Azahar 2026-12-04, with the save: `azahar --keep-saves`; without one
    the new game does not set the world up in that script).
57. **A game opens all its sounds at the start.** One file opened for each costs more than what is read from it. `port.py assets`
    writes the header and coefficients of every .dsp into one list (`romfs/_made/sounds.idx`), and `platform/3ds/media.c` opens
    no file to load a sound. Short sounds (up to 256 KB) are then read ahead by the reader thread, one at a time; a longer one
    is read when it is played. A sound that is not in the list is read from its own file. `build` does not run `assets`: after a
    new sound run `assets` first. runtime.log's "sound:" line says how many were read ahead.
58. **An XML read by index needs no lists.** `x.child(n)[i]` and `x.child(n).length()` in a loop made a list of all children each
    time; they are `Xml_childAt` / `Xml_childCount` now (`emit.py xml_lists`, test `T_XmlLists`). With 57: Anodyne's start 1950 ->
    646 ms (Azahar 2026-12-04, frame 13).
59. **The same text is often read again and again.** LevelUp takes its 885 KB level out of the program and parses it eleven times
    at the start. From the second time on an embedded file and the tree of an XML text (4 KB to 1 MB) are kept weakly and copied
    (`as3rt.h AS3_AGAIN`, test `T_SameAgain`): the program gets its own copy, and the collector may drop the kept one.
60. **Look at the data when a fast path is not taken.** 56 did nothing for LevelUp because its rows begin with a space and a tab;
    `as3_split_nums` drops spaces around a number now, as `Number()` does (`T_SplitSpaces`). `a.push(new Rectangle(x, y, w, h))`
    keeps the four numbers in the item until it is read (`emit.py push_rect`, `T_PushRect`). With 57 to 60 LevelUp's level start
    went from 3274 to 1636 ms (Azahar 2026-12-04, frame 734); what is left is spread over many things.
61. **`left`, `top`, `right`, `bottom` of a Rectangle in an untyped variable** read as undefined until 2026-12-04 (`as3rt.c
    rect_edge`). A value computed by the engine struct's getter needs its own case in `dyn_get` and `dyn_set`.
62. **One frame of seconds in a console's log may be the Rosalina menu.** L + DOWN + SELECT opens Luma3DS's menu and the program
    stands still until it is closed; the time is then in any part of that frame (game, gpu play). Seven recordings of 2026-12-04
    had one such frame of 4 to 6 s, each where play.txt has the three buttons down. Look there before looking for slow code.
