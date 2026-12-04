/* A tile map in relief (relief.h). */
#include "relief.h"
#include <stdlib.h>
#include <string.h>

enum { BLOCK = 10, SIDE = 8, BLOCKS = 24 }; /* tiles of a block each way; columns kept beyond its sides (the largest shift); blocks kept */

typedef struct Block {
	const void *map;
	const BitmapData *sheet;
	int bx, by;
	int tiles[(BLOCK + 2) * (BLOCK + 1)]; /* its tiles, one column more at each side, one row more below */
	BitmapData *level[RELIEF_LEVELS];
	bool used[RELIEF_LEVELS];
	uint32_t asked;
} Block;
static Block blocks[BLOCKS];
static uint32_t asks;

/* the block that is made: heights and colours, SIDE columns more at each side */
static uint8_t *high;
static uint32_t *colour;
static size_t room;

const uint8_t *Relief_heights(const ReliefRuns *sheets, const char *name, int tileW, int tileH, int *tiles)
{
	static uint8_t *heights;
	static const ReliefRuns *from;
	if (name == NULL || sheets == NULL) {
		return NULL;
	}
	if (from == NULL || strcmp(from->name, name) != 0) {
		const ReliefRuns *s = sheets;
		while (s->name != NULL && strcmp(s->name, name) != 0)
			s++;
		if (s->name == NULL) {
			return NULL;
		}
		size_t size = (size_t)s->tiles * (size_t)(tileW * tileH);
		uint8_t *made = malloc(size);
		if (made == NULL) {
			return NULL;
		}
		const uint8_t *r = s->runs;
		for (size_t at = 0; at < size; r++) {
			size_t n = (size_t)(*r >> 3) + 1;
			memset(made + at, *r & 7, n < size - at ? n : size - at);
			at += n;
		}
		free(heights);
		heights = made, from = s;
	}
	*tiles = from->tiles;
	return heights;
}

bool Relief_picture(const ReliefRuns *sheets, const char *name, int frame, int w, int h, const signed char *shift)
{
	for (const ReliefRuns *s = sheets; s != NULL && s->name != NULL; s++)
		if (strcmp(s->name, name) == 0 && frame >= 0 && frame < s->tiles) {
			Stereo_picture(s->runs, frame, w, h, shift);
			return true;
		}
	return false;
}

static void compose(const Relief *r, const Block *b, int w, int h, int full)
{
	const uint32_t *px = BitmapData_pixelsNow(r->sheet);
	int across = r->sheet->width / r->tileW, count = across * (r->sheet->height / r->tileH);
	memset(colour, 0, sizeof *colour * (size_t)(full * h));
	memset(high, r->floor, (size_t)(full * h));
	for (int ty = 0; ty * r->tileH < h; ty++) {
		for (int tx = 0; tx < BLOCK + 2; tx++) {
			int t = b->tiles[ty * (BLOCK + 2) + tx], under = b->tiles[(ty + 1) * (BLOCK + 2) + tx];
			if (t <= 0 || t >= count) {
				continue;
			}
			const uint8_t *th = t < r->tiles ? r->heights + t * r->tileW * r->tileH : NULL;
			bool foot = under > 0 && under < r->tiles && r->heights[under * r->tileW * r->tileH + r->tileW / 2] <= r->floor;
			for (int y = 0; y < r->tileH; y++) {
				for (int x = 0; x < r->tileW; x++) {
					int at = SIDE + (tx - 1) * r->tileW + x;
					if (at < 0 || at >= full) {
						continue;
					}
					int l = th != NULL ? th[y * r->tileW + x] : r->floor;
					if (foot && y >= r->tileH - r->footRows && l > r->foot) {
						l = r->foot;
					}
					colour[(ty * r->tileH + y) * full + at] = px[(t / across * r->tileH + y) * r->sheet->width + t % across * r->tileW + x];
					high[(ty * r->tileH + y) * full + at] = (uint8_t)l;
				}
			}
		}
	}
	/* beyond the map's own side the ground goes on, mirrored */
	bool first = b->bx == 0, last = (b->bx + 1) * BLOCK >= r->cols;
	int end = SIDE + (last ? (r->cols - b->bx * BLOCK) * r->tileW : w);
	for (int y = 0; y < h; y++) {
		uint32_t *c = colour + y * full;
		uint8_t *l = high + y * full;
		for (int x = 0; first && x < SIDE; x++) {
			c[x] = c[2 * SIDE - 1 - x], l[x] = l[2 * SIDE - 1 - x];
		}
		for (int x = 0; last && x < SIDE && end + x < full; x++) {
			c[end + x] = c[end - 1 - x], l[end + x] = l[end - 1 - x];
		}
	}
}

static void cut(const Relief *r, Block *b)
{
	int w = BLOCK * r->tileW, h = BLOCK * r->tileH, full = w + 2 * SIDE;
	memset(b->used, 0, sizeof b->used);
	if ((size_t)(full * h) > room) {
		free(high), free(colour);
		room = (size_t)(full * h);
		high = malloc(room), colour = malloc(room * sizeof *colour);
		if (high == NULL || colour == NULL) {
			room = 0;
			return;
		}
	}
	compose(r, b, w, h, full);
	uint32_t *out[RELIEF_LEVELS] = {NULL};
	for (int i = 0; i < full * h; i++) {
		if (colour[i] >> 24) {
			b->used[high[i]] = true;
		}
	}
	for (int k = 0; k < RELIEF_LEVELS; k++) {
		if (!b->used[k]) {
			continue;
		}
		if (b->level[k] == NULL || b->level[k]->width != full || b->level[k]->height != h) {
			b->level[k] = BitmapData_new(full, h, true, 0);
		} else {
			BitmapData_fillRect(b->level[k], Rectangle_new(0, 0, full, h), 0);
		}
		/* (written, so that the pixels are its own and the GPU asks for them again) */
		BitmapData_setPixel32(b->level[k], 0, 0, 0xFF000000u);
		BitmapData_setPixel32(b->level[k], 0, 0, 0);
		out[k] = BitmapData_pixelsNow(b->level[k]);
	}
	for (int y = 0; y < h; y++) {
		const uint32_t *c = colour + y * full;
		const uint8_t *l = high + y * full;
		for (int x = 0; x < full; x++) {
			if (c[x] >> 24 == 0) {
				continue;
			}
			int low = l[x];
			out[low][y * full + x] = c[x];
			/* the higher pixels to the left move away to the left: the ground here goes on under them */
			int step = x > 0 ? l[x - 1] - low : 0;
			for (int i = 0; i < step && x - 1 - i >= 0 && l[x - 1 - i] > low && c[x - 1 - i] >> 24 == 255; i++) {
				int from = x + i < full && l[x + i] == low && c[x + i] >> 24 ? x + i : x;
				out[low][y * full + x - 1 - i] = c[from];
			}
		}
	}
}

static Block *block_of(const Relief *r, int bx, int by)
{
	int now[(BLOCK + 2) * (BLOCK + 1)];
	for (int y = 0, i = 0; y < BLOCK + 1; y++)
		for (int x = -1; x <= BLOCK; x++, i++) {
			int col = bx * BLOCK + x, row = by * BLOCK + y;
			now[i] = col >= 0 && col < r->cols && row < r->rows ? r->tile(r->map, col, row) : 0;
		}
	Block *b = NULL, *oldest = &blocks[0];
	for (int i = 0; i < BLOCKS && b == NULL; i++) {
		if (blocks[i].map == r->map && blocks[i].sheet == r->sheet && blocks[i].bx == bx && blocks[i].by == by) {
			b = &blocks[i];
		} else if (blocks[i].asked < oldest->asked) {
			oldest = &blocks[i];
		}
	}
	if (b == NULL || memcmp(b->tiles, now, sizeof now) != 0) {
		b = b != NULL ? b : oldest;
		b->map = r->map, b->sheet = r->sheet, b->bx = bx, b->by = by;
		memcpy(b->tiles, now, sizeof now);
		cut(r, b);
	}
	b->asked = ++asks;
	return b;
}

void Relief_draw(BitmapData *dst, const Relief *r, int x, int y)
{
	int w = BLOCK * r->tileW, h = BLOCK * r->tileH;
	Block *seen[BLOCKS / 2];
	int n = 0;
	for (int by = 0; by * BLOCK < r->rows; by++)
		for (int bx = 0; bx * BLOCK < r->cols && n < BLOCKS / 2; bx++)
			if (x + bx * w > -w && y + by * h > -h && x + bx * w < dst->width && y + by * h < dst->height) {
				seen[n++] = block_of(r, bx, by);
			}
	/* all blocks of one height before the next: a block's ground does not come over its neighbour's trees */
	for (int k = 0; k < RELIEF_LEVELS; k++) {
		int32_t was = Stereo_enter((float)r->shift[k] / 8.0f);
		for (int i = 0; i < n; i++) {
			const Block *b = seen[i];
			if (!b->used[k] || b->level[k] == NULL) {
				continue;
			}
			/* its columns beyond the side: the neighbour's, or (the map ends) only where the picture ends too */
			int px = x + b->bx * w, left = b->bx > 0 || px <= 0 ? SIDE : 0;
			bool last = (b->bx + 1) * BLOCK >= r->cols;
			int wide = last ? (r->cols - b->bx * BLOCK) * r->tileW : w;
			int right = !last || px + wide >= dst->width ? SIDE : 0;
			BitmapData_copyPixels(dst, b->level[k], Rectangle_new(SIDE - left, 0, left + wide + right, h), Point_new(px - left, y + b->by * h), true);
		}
		Stereo_leave(was);
	}
}
