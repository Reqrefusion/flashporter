/* Scripted input for tests: the same file format drives the PC runner (--script)
 * and the 3DS program (sdmc:/3ds/<game>/autotest.txt).
 *
 *   # comment
 *   <frame> btn A down         console button (A B X Y L R ZL ZR UP DOWN LEFT RIGHT SELECT START)
 *   <frame> btn A up
 *   <frame> touch 160 120      stylus down at lower-screen pixel x y
 *   <frame> touch up
 *   <frame> circle 0.5 -1.0    Circle Pad position (x y, each -1..1)
 *   seed 0.25                  FlxG.globalSeed start value (0..1)
 *   slider 0.8                 3D slider (0..1)
 *   freeze 600                 3DS only: stop advancing after this frame (the picture stays)
 *   random 12345               Math.random's seed (translated games; a recorded play, below)
 *   <frame> clock 16683        getTimer() at that frame, in ms: a recorded play replays the time
 *                              steps the person had, so the game does exactly what it did then
 *   <frame> do <command>       a command for the program itself, given to Script_doHook when the
 *                              frame comes (translated Flash programs: platform/flash/flash_port.c
 *                              Flash_command: set / call / ifis / ifnot / log on AS3 names). Tests
 *                              that drive a game from inside (tests/crawl_translated.py)
 *
 * A RECORDED PLAY (platform/flash/main_3ds.c): when a translated game runs without autotest.txt, every
 * change of the buttons and the stylus, the clock of every frame and Math.random's seed go to
 * sdmc:/3ds/<game>/play_record.txt, in this format, and the save files (*.sol) as they were at the
 * start to *.sol.start. Renamed to autotest.txt (with the .sol.start files copied back) it plays the
 * same game again on the 3DS, and with --script on the PC: what a person found once is tried again
 * as often as needed without playing it again.
 */
#ifndef FLASHPORTER_SCRIPT_H
#define FLASHPORTER_SCRIPT_H
#include <stdbool.h>
#include <stdint.h>

typedef struct ScriptState {
	uint32_t buttons;
	bool touching;
	int touchX, touchY;
	float circleX, circleY;
	bool clockSet;      /* a `clock` line came: getTimer() is clockMs from this frame on */
	int32_t clockMs;
} ScriptState;

extern double Script_seed;    /* < 0 = not set */
extern float Script_slider;   /* < 0 = not set */
extern uint32_t Script_freeze; /* 0 = not set */
extern int64_t Script_random;  /* "random N": Math.random's seed; < 0 = not set */
/* "realtime 1": the console runs the game on its real clock, as when a person plays (frames are
   dropped when it is slow, the game sees the real time step); the script's frame numbers count the
   game's frames. Default: one game frame per screen frame on a fixed clock (the PC runner's frames). */
extern bool Script_realtime;
/* "gpu_prof 1": the 3DS GPU player measures its CPU time by eye and kind of work (runtime.log line
   "gpu play CPU"). Off by default: the measuring itself costs about 1 ms a frame (KingdomGen, Azahar) */
extern bool Script_gpuProf;

/* returns the number of events, or -1 when the file cannot be opened */
int Script_load(const char *path);
/* applies every event with event.frame <= frame that was not applied yet */
void Script_apply(uint32_t frame, ScriptState *state);
/* receives the text after "do" of each `do` line when its frame comes; NULL = such lines are ignored */
extern void (*Script_doHook)(const char *command);

#endif
