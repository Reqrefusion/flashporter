/* Relief: a tile map for the 3D slider whose tiles have a height, for a game seen from above (Anodyne) or any map with parts
   that stand out. The map is cut into one picture per height, each drawn with a shift of its own. What a higher pixel uncovers
   for the right eye was never drawn by the game: the lower ground beside it goes on there, mirrored (the outline of a
   tree repeated beside it looked like a hard shadow). The left eye is the game's own picture, pixel for pixel.
   The heights come from tools/relief.py: depth maps of the game's rooms by iw3 (Depth Anything). */
#ifndef RELIEF_H
#define RELIEF_H
#include "flash/flash.h"

enum { RELIEF_LEVELS = 8 };

/* the heights of a tile sheet as tools/relief.py writes them: runs of (length - 1) << 3 | level, tile after tile */
typedef struct ReliefRuns { const char *name; int tiles; const uint8_t *runs; } ReliefRuns;

typedef struct Relief {
	const void *map;                      /* whose tiles: a name for the pictures that are kept */
	BitmapData *sheet;                    /* the tiles, in rows; tile 0 is empty */
	int tileW, tileH, cols, rows;         /* a tile in pixels, the map in tiles */
	int (*tile)(const void *map, int col, int row);
	const uint8_t *heights;               /* heights[(tile * tileH + y) * tileW + x], 0 .. RELIEF_LEVELS - 1 */
	int tiles;                            /* how many tiles have one */
	int floor;                            /* the level one walks on */
	int foot, footRows;                   /* the lowest rows of what stands on the floor are no higher than this: who walks in front covers them */
	const signed char *shift;             /* the right eye's shift of each level, in pixels at a Stereo_maxShift of 8 */
} Relief;

/* the heights of the sheet `name` (kept until another one is asked for), NULL: it has none */
const uint8_t *Relief_heights(const ReliefRuns *sheets, const char *name, int tileW, int tileH, int *tiles);
/* the map with its corner at x, y of dst. Draws only what is seen. */
void Relief_draw(BitmapData *dst, const Relief *r, int x, int y);

/* ONE PICTURE, not a map: a big painted one, or the frames of an animation (heights by tools/relief.py picture_levels: the frames
   are the tiles of the sheet `name`). Until Stereo_lie() the sprite that is drawn, a bitmap of w x h, is in relief
   (flash.h Stereo_picture). false: no such name, nothing changes */
bool Relief_picture(const ReliefRuns *sheets, const char *name, int frame, int w, int h, const signed char *shift);

#endif
