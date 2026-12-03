/* The recorded plays kept on the SD card: <data folder>/plays/<number>/
 *
 *   play.txt      the recording (platform/common/script.h), its last line "# end" when the game was left as usual
 *   *.sol         the save files as they were when that play began
 *   problem.txt   only when something went wrong: a line for each thing, with its frame
 *   runtime.log, stderr.txt, crash.txt   of a play with a problem, put there when the game starts the next time
 *
 * Before, only the last play was there (play_record.txt): who opened the game again after a crash lost it. The last
 * PLAYS_KEPT are kept, and of the older ones the last PROBLEMS_KEPT with a problem.txt. tools/plays.py lists them, plays
 * them again and makes tests of them. */
#ifndef FLASHPORTER_PLAYS_H
#define FLASHPORTER_PLAYS_H
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>

/* before the game, its log files and its crash file are opened: the last play's log files go to its folder if it had a
   problem, old plays go, and a new folder with the save files is made. NULL: no card */
FILE *Plays_begin(const char *dataRoot, uint32_t seed, int64_t dateMs, float slider);
/* something went wrong: a line in this play's problem.txt. kind: "crash", "error", "memory", "stuck", "marked" */
void Plays_problem(uint32_t frame, const char *kind, const char *text);

#endif
