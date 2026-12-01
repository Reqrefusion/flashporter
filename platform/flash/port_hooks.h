/* The per-game hooks of a translated game (docs/PORTING_GUIDE.md section 7.1).
 *
 * tools/port.py writes their default versions into translated/game/gen/PortHooks.c, so every game has
 * them and nothing changes for a game that does not replace them. A game replaces one in its own
 * port/common/PortHooks.c, port/3ds/PortHooks.c or port/pc/PortHooks.c (the override system,
 * tools/port_override.py), with the game's own types at hand (the file includes game.h).
 *
 *   PortHooks_drawBottom   the lower screen (320 x 240), drawn after every game frame into dst (an opaque
 *                          CPU bitmap, its last picture still in it). false = the default: the stage
 *                          again, as large as fits, and the stylus points at it (Flash_fitBottom).
 *                          While a game draws its own lower screen, the stylus is not a mouse.
 *
 * The helpers below draw into such a picture; text uses the Flash layer's fonts ("system" is Flixel's
 * nokiafc22; the sizes tools/port.py makes: 8, 10, 12, 16, 20, 24, 32, ...).
 */
#ifndef PORT_HOOKS_H
#define PORT_HOOKS_H
#include "game/game.h"

bool PortHooks_drawBottom(BitmapData *dst);

/* a filled rectangle (colour 0xAARRGGBB; an alpha below 0xFF is blended) */
void PortHooks_rect(BitmapData *dst, int x, int y, int w, int h, uint32_t color);
/* text in the box x .. x + w, lines split at '\n'; align "left", "center" or "right"; font NULL = "system" */
void PortHooks_text(BitmapData *dst, int x, int y, int w, const char *text, int size, uint32_t color, const char *align,
	const char *font);
/* frames shown so far (blinking) */
extern uint32_t PortHooks_frame;

#endif
