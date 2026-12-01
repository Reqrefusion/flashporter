/* The console buttons: the same bits on the 3DS, in test scripts (script.c) and in platform/flash. */
#ifndef FLASHPORTER_BUTTONS_H
#define FLASHPORTER_BUTTONS_H
/* ---- console buttons (the same bits on the 3DS and in host test scripts) ---- */
enum {
	PORT_BTN_A = 1 << 0,
	PORT_BTN_B = 1 << 1,
	PORT_BTN_X = 1 << 2,
	PORT_BTN_Y = 1 << 3,
	PORT_BTN_L = 1 << 4,
	PORT_BTN_R = 1 << 5,
	PORT_BTN_ZL = 1 << 6, /* New 3DS only */
	PORT_BTN_ZR = 1 << 7, /* New 3DS only */
	PORT_BTN_UP = 1 << 8, /* D-pad or Circle Pad */
	PORT_BTN_DOWN = 1 << 9,
	PORT_BTN_LEFT = 1 << 10,
	PORT_BTN_RIGHT = 1 << 11,
	PORT_BTN_SELECT = 1 << 12,
	PORT_BTN_START = 1 << 13, /* reserved: opens the pause menu, cannot be mapped */
	PORT_BTN_TOUCH = 1 << 14, /* the stylus touches the lower screen */
};
#endif
