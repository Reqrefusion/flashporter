/* as FlxSprite.c here: the depth of a tile map */
#include "platform/flash/port_hooks.h"

void FlxTilemap_draw(FlxTilemap *self)
{
	float depth = 0;
	if (!PortHooks_layer(self, &depth)) {
		return;
	}
	int32_t was = Stereo_enter(depth);
	FlxTilemap_draw__base(self);
	Stereo_leave(was);
}
