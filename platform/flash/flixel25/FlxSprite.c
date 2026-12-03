/* Flixel 2.5's FlxSprite.draw asks the game's PortHooks_layer first (platform/flash/port_hooks.h). Put around the generated
   function by tools/port_override.py when the game's port/ defines PortHooks_layer; a port/ file of the game that replaces
   this function itself wins. ADAPTATION: Flash has no stereo picture and no second screen. */
#include "platform/flash/port_hooks.h"

void FlxSprite_draw(FlxSprite *self)
{
	float depth = 0;
	if (!PortHooks_layer(self, &depth)) {
		return;
	}
	int32_t was = Stereo_enter(depth);
	FlxSprite_draw__base(self);
	Stereo_leave(was);
}
