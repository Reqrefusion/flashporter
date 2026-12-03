/* A stylus as a mouse. A stylus is on the screen or it is not; a Flash program knows a mouse that is first OVER a thing
 * and then pressed. So: the first frame of a touch only moves the mouse there (buttons show that the mouse is over them,
 * in the order Flash has), the next one presses it, and it comes up when the stylus does. With `onRelease` the mouse is
 * only over things as long as the stylus is on the screen; the click (down, up) comes where it leaves: the player
 * reads a price first and slides off the button to change his mind (port.json "touch": {"click_on_release": [states]}).
 */
#ifndef PORT_PEN_H
#define PORT_PEN_H
#include <stdbool.h>

typedef struct {
	enum { PEN_UP, PEN_OVER, PEN_DOWN } phase;
	bool onRelease; /* of this touch: what was asked for when it began */
	bool ended;     /* the touch was over before the button went down: the next touch is another one */
	double x, y;    /* where the mouse is: it stays there when the stylus is gone */
} Pen;

/* one frame. touching, x, y: the stylus; onRelease is looked at when a touch begins. True: the mouse button is down in
   this frame. pen->phase == PEN_OVER: the mouse is there, its button up. */
bool Pen_step(Pen *pen, bool touching, double x, double y, bool onRelease);

#endif
