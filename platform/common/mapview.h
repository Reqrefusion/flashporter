/* A window on a map that is larger than it: the map follows a place (the player), the stylus pulls it elsewhere, and it comes
 * back when the player goes on. Units: whatever the map counts in (rooms, tiles); zoom = pixels for one of them.
 */
#ifndef PORT_MAPVIEW_H
#define PORT_MAPVIEW_H
#include <stdbool.h>

typedef struct {
	double zoom;      /* pixels for one unit: set it before the first use, then MapView_zoom */
	double x, y;      /* the place of the map in the middle of the window */
	bool started, held, away; /* away: the stylus pulled it from the player */
	int penX, penY;
	double fromX, fromY; /* where the player was then */
} MapView;

/* one frame: a window of w x h pixels on a map of mapW x mapH units, the player at hereX, hereY, the stylus (touching: on this
   map) at penX, penY. *left, *top: where the corner of the map is, in pixels from the corner of the window */
void MapView_step(MapView *v, int w, int h, double mapW, double mapH, double hereX, double hereY, bool touching, int penX, int penY,
	int *left, int *top);
/* the next larger (+1) or smaller (-1) of these zooms (the smallest first); false: there is none */
bool MapView_zoom(MapView *v, const double *zooms, int count, int step);

#endif
