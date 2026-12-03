/* as FlxSprite.c here: a hidden button hides its label too (its depth is asked by FlxSprite.draw) */
#include "platform/flash/port_hooks.h"

void FlxButton_draw(FlxButton *self)
{
	float depth = 0;
	if (PortHooks_layer(self, &depth)) {
		FlxButton_draw__base(self);
	}
}
