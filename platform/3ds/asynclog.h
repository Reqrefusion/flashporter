/* Files written to the SD card by a thread of their own. runtime.log and the recorded play were written by the game's
 * thread (every second, every five): a card that is busy then held a frame up. fprintf and fflush on these streams
 * only copy into memory; the thread writes what is there about once a second, or when the buffer is a quarter full.
 * The same thread sees a game that stands still (AsyncLog_alive). */
#ifndef FLASHPORTER_ASYNCLOG_H
#define FLASHPORTER_ASYNCLOG_H
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>

/* a new file, opened for writing; bytes: its memory (a power of two). NULL: it could not be made. Without a thread
   or memory it is an ordinary file. fclose writes the rest. */
FILE *AsyncLog_open(const char *path, uint32_t bytes);
/* everything fflush'ed so far is in the files when this returns (the HOME menu, a program that ends) */
void AsyncLog_sync(void);
/* the same from a crash: never waits for long, and writes itself when the thread does not */
void AsyncLog_crash(void);
/* a card that needs seconds to find room for a new piece of a file: the thread writes only when a buffer is half full,
   the game stands still, or the program ends */
void AsyncLog_lazy(void);
/* the game's loop runs (called every loop, with its frame number). stuck(frame, seconds): called by the log's thread
   once when it has not for `seconds`; away: the program is in the HOME menu, the time does not count */
void AsyncLog_alive(uint32_t frame);
void AsyncLog_away(bool away);
void AsyncLog_onStuck(int seconds, void (*stuck)(uint32_t frame, int seconds));

#endif
