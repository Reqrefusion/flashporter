/* as2c tests on the 3DS (run_tests.py --3ds): runs every test class and writes each one's
 * trace() output to sdmc:/3ds/as2c_tests/<Test>.out, ending with a line "#END". A test that
 * crashes leaves a file without "#END"; run_tests.py then starts the program again with the next
 * test ("start N" in autotest.txt, written by tools/azahar_shot.ps1).
 * The list of tests (TESTS) comes from run_tests.py through tests_3ds.h. */
#include <3ds.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "game/game.h"
#include "tests_3ds.h"

#define DIR "sdmc:/3ds/as2c_tests"

void Game_static_init(void);

/* FlashMediaBackend_musicEnabled / masterVolume: flash/sound_backend.c */

/* the program's global variables for the collector (as platform/flash/main_3ds.c) */
extern char __exidx_end[], __bss_end__[];
extern u32 __ctru_heap_size;
#include <malloc.h>
static uint32_t free_memory_kb(void)
{
	struct mallinfo mi = mallinfo();
	size_t used = (size_t)mi.uordblks;
	return used < __ctru_heap_size ? (uint32_t)((__ctru_heap_size - used) / 1024) : 0;
}

int main(void)
{
	/* the memory collector on, as in a game, and every 1000 allocations: the collector and its
	   small-block pool are tested on the 32-bit console too (only the PC ran them before; without it
	   the tests never freed anything and a memory-hungry test ran out after others) */
	volatile char stackBase = 0;
	as3_gc_set_stack_base((const char *)&stackBase + 256);
	{
		uintptr_t data = ((uintptr_t)__exidx_end + 0xfffu) & ~(uintptr_t)0xfffu;
		as3_gc_add_root((const void *)data, (size_t)((uintptr_t)__bss_end__ - data));
	}
	as3_gc_free_kb = free_memory_kb;
	as3_gc_enabled = true;
	as3_gc_stress = 1000;
	/* as a translated game runs (platform/flash): incremental collections (a marking step every 1000
	   allocations here), each checked against a full marking (as3.h AS3_GC_VERIFY) */
	as3_gc_incremental = true;
	as3_gc_verify = true;
	gfxInitDefault();
	consoleInit(GFX_TOP, NULL);
	printf("as2c tests on the 3DS\n");
	int start = 0, only = 0; /* autotest.txt: "start N" (first test), "count N" (how many; 0 = all) */
	FILE *a = fopen(DIR "/autotest.txt", "r");
	if (a != NULL) {
		char line[64] = {0};
		while (fgets(line, sizeof line, a))
			if (strncmp(line, "start ", 6) == 0)
				start = atoi(line + 6);
			else if (strncmp(line, "count ", 6) == 0)
				only = atoi(line + 6);
		fclose(a);
	}
	As3_traceOn = true;
	BitmapData_lazyPixels = true; /* as in a translated game (platform/flash): pixels made when first used */
	{ /* SharedObject files: a folder with an as2c_flushfail.sol FOLDER in it (run_tests.py data_dir) */
		extern const char *As3_dataRoot;
		As3_dataRoot = DIR "/data";
	}
	/* the embedded files (cases/pics) are inside the .3dsx (romfs), so copying the .3dsx alone
	   is enough on a real 3DS: with the pictures only on the emulator's SD card, a test on a real
	   one found no tiles, FlxTilemap.findPath gave null and T_Path crashed (Luma crash dump) */
	if (R_FAILED(romfsInit())) {
		printf("romfs missing: the test pictures are not there\n");
		Embed_root = DIR;
	} else
		Embed_root = "romfs:";
	{
		extern const char *TextField_fontRoot;
		static char fontRoot[256];
		snprintf(fontRoot, sizeof fontRoot, "%s/fonts", Embed_root);
		TextField_fontRoot = fontRoot;
	}
	Game_static_init();
	FlxTestSetUp_static_init();
	FlxTestSetUp_setUp(); /* FlxG.init without a FlxGame (cases/FlxTestSetUp.as) */
	int count = (int)(sizeof TESTS / sizeof TESTS[0]);
	/* runtime.log: a line per test, so tools/azahar_shot.ps1 can stop as soon as all are done
	   (-DoneText) or when nothing moves any more (-StallSeconds: a test hung or crashed) */
	FILE *log = fopen(DIR "/runtime.log", "w");
	if (only > 0 && start + only < count)
		count = start + only;
	for (int i = start; i < count; i++) {
		if (log != NULL) {
			fprintf(log, "start %s\n", TESTS[i].name);
			fflush(log);
		}
		char path[128];
		snprintf(path, sizeof path, DIR "/%s.out", TESTS[i].name);
		FILE *f = fopen(path, "w");
		printf("%-14s ", TESTS[i].name);
		As3_traceFile = f;
		TESTS[i].run();
		As3_traceFile = NULL;
		if (f != NULL) {
			fprintf(f, "#END\n");
			fclose(f);
		}
		printf("done\n");
	}
	FILE *d = fopen(DIR "/all_done.txt", "w");
	if (d != NULL)
		fclose(d);
	if (log != NULL) {
		fprintf(log, "TESTS FINISHED\n");
		fclose(log);
	}
	printf("\nall done. START: exit\n");
	while (aptMainLoop()) {
		gspWaitForVBlank();
		hidScanInput();
		if (hidKeysDown() & KEY_START)
			break;
	}
	romfsExit();
	gfxExit();
	return 0;
}
