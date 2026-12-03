/* the stylus as a mouse: pen.h */
#include "pen.h"

bool Pen_step(Pen *pen, bool touching, double x, double y, bool onRelease)
{
	if (pen->phase == PEN_UP) {
		if (!touching) {
			return false;
		}
		pen->phase = PEN_OVER;
		pen->onRelease = onRelease;
		pen->x = x, pen->y = y;
		return false;
	}
	if (pen->phase == PEN_OVER) {
		if (touching) {
			pen->x = x, pen->y = y;
		}
		if (pen->onRelease && touching) {
			return false;
		}
		pen->ended = !touching;
		pen->phase = PEN_DOWN; /* (also when the touch was one frame long: no tap is lost) */
		return true;
	}
	if (touching && !pen->ended) {
		pen->x = x, pen->y = y;
		return true;
	}
	pen->phase = PEN_UP;
	return false;
}
