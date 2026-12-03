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

/*   PortHooks_layer        (Flixel 2.5) asked for every FlxSprite (texts, buttons, particles too) and FlxTilemap before
 *                          it is drawn: false = not drawn (the lower screen shows it already); else *depth, 0 when it
 *                          is asked: -1 = out of the screen .. 0 = on it .. +1 = far away (the 3D slider; flash.h
 *                          Stereo_enter). A thing drawn over another is never behind it: the eyes would not agree.
 *                          Only a game whose port/ defines it is asked (tools/port_override.py puts
 *                          platform/flash/flixel25/ around the generated draw functions then).
 */
bool PortHooks_layer(void *object, float *depth);

/* FlxG.state when it is a T, else NULL (also while the preloader runs; Flixel 2.5) */
#define PORT_STATE(T) ((T *)(FlxG__game != NULL && FlxG__game->_state != NULL && as3_is(FlxG__game->_state, &T##_class) ? FlxG__game->_state : NULL))

/* a filled rectangle (colour 0xAARRGGBB; an alpha below 0xFF is blended) */
void PortHooks_rect(BitmapData *dst, int x, int y, int w, int h, uint32_t color);
/* text in the box x .. x + w, lines split at '\n'; align "left", "center" or "right"; font NULL = "system" */
void PortHooks_text(BitmapData *dst, int x, int y, int w, const char *text, int size, uint32_t color, const char *align,
	const char *font);
/* a framed bar, full at value = max */
void PortHooks_bar(BitmapData *dst, int x, int y, int w, int h, Number value, Number max, uint32_t color);
/* Touch buttons on a game's own lower screen. A touch there is the mouse button on the Flixel button with this label
   text, as a FLASH_KEY_MOUSE key line with a label (flash_port.h); a touch anywhere else is the console button TOUCH of
   the key lines. Call it in PortHooks_drawBottom for each area, every time; true while it is touched. */
bool PortHooks_touchArea(int x, int y, int w, int h, const char *label);
/* every Flixel button of the state as a big touch button in this part of the screen; returns how many */
int PortHooks_buttons(BitmapData *dst, int x, int y, int w, int h);
/* frames shown so far (blinking) */
extern uint32_t PortHooks_frame;

#endif
