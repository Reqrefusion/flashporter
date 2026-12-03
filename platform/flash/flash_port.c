/* See flash_port.h. */
#include "flash_port.h"
#include "port_hooks.h"

void Game_static_init(void); /* game/gen/classes.c */

FlashKey Flash_keyMap[FLASH_MAX_KEYS] = {
	{PORT_BTN_UP, 38}, {PORT_BTN_DOWN, 40}, {PORT_BTN_LEFT, 37}, {PORT_BTN_RIGHT, 39},
	{PORT_BTN_A, 88}, {PORT_BTN_B, 67}, {PORT_BTN_X, 90}, {PORT_BTN_Y, 32},
	{PORT_BTN_L, 16}, {PORT_BTN_R, 17}, {PORT_BTN_SELECT, 27}, {PORT_BTN_START, 13},
};

int Flash_stageW, Flash_stageH;
/* FlashMediaBackend_musicEnabled / masterVolume: flash/sound_backend.c */
static Any stage;
static uint32_t stageColor;
static uint32_t lastButtons;
static bool lastTouching;
static BitmapData *screen, *stagePicture;
/* the game's own lower screen (port_hooks.h PortHooks_drawBottom): its CPU picture, and on the GPU path
   the view it is copied into (gpuview.h) */
static BitmapData *bottomPicture, *bottomView;
static bool bottomOwn;
uint32_t PortHooks_frame;
uint64_t Flash_bottomUs;

bool Flash_gpu, Flash_gpuReference;
/* what the GPU player reads (platform/common/gpuview.h) */
PortView Port_views[PORT_MAX_VIEWS];
int Port_viewCount, Port_sceneW, Port_sceneH;
bool Port_stereo, Port_windowed;
int Port_windowX, Port_windowY;
float Port_mirrorScale, Port_mirrorX, Port_mirrorY;
void (*Flash_noteHook)(const char *line);

void Port_note(const char *text)
{
	if (Flash_noteHook)
		Flash_noteHook(text);
	else
		fprintf(stderr, "%s\n", text);
}

static const As3Class *need_class(const char *name)
{
	const As3Class *k = as3_class_named(name);
	if (k == NULL)
		fprintf(stderr, "flash port: the program has no class %s\n", name);
	return k;
}

static Any make(const char *name, int argc, const Any *argv)
{
	const As3Class *k = need_class(name);
	return k != NULL ? as3_newv(k, argc, argv) : ANY_NULL;
}

bool Flash_init(const char *documentClass, int stageWidth, int stageHeight, uint32_t color, Number frameRate)
{
	/* a Flash program never frees memory itself: the collector is always on (as3/as3gc.c) */
	as3_gc_enabled = true;
	As3_stepHook = Port_note; /* as2c --trace: a line before each statement of the traced functions */
	Game_static_init();
	if (Flash_game.keys != NULL) {
		int n = 0;
		for (; n < FLASH_MAX_KEYS - 1 && Flash_game.keys[n].button; n++)
			Flash_keyMap[n] = Flash_game.keys[n];
		Flash_keyMap[n] = (FlashKey){0, 0};
	}
	Flash_stageW = stageWidth;
	Flash_stageH = stageHeight;
	stageColor = color;
	stage = make("Stage", 2, (Any[]){any_num(stageWidth), any_num(stageHeight)});
	if (stage.tag != ANY_T_OBJ)
		return false;
	dyn_set(stage, "color", any_num(color));
	dyn_set(stage, "frameRate", any_num(frameRate));
	/* the document class is made on the stage: `stage` works in its constructor (Flash) */
	const As3Class *display = need_class("DisplayObject");
	if (display == NULL)
		return false;
	dyn_set(any_class(display), "adoptingStage", stage);
	const As3Class *docClass = need_class(documentClass);
	if (docClass == NULL)
		return false;
	dyn_set(any_class(display), "adoptingClass", any_class(docClass));
	if (Flash_gpu) {
		/* the GPU path: the stage picture is the recorded screen (DisplayObject.layerTarget: what is
		   drawn pixel by pixel goes into it through small layer bitmaps) */
		stagePicture = BitmapData_new(stageWidth, stageHeight, false, 0xFF000000u | color);
		Gpu_autoSurfaces = true;
		Gpu_noteHook = Port_note;
		dyn_set(any_class(display), "layerTarget", any_raw(stagePicture));
	}
	Any doc = as3_newv(docClass, 0, NULL);
	dyn_set(any_class(display), "adoptingStage", ANY_NULL);
	dyn_set(any_class(display), "adoptingClass", ANY_NULL);
	return doc.tag == ANY_T_OBJ;
}

/* the character a key gives without shift (KeyboardEvent.charCode) */
static uint32_t char_code(uint32_t keyCode)
{
	if (keyCode >= 65 && keyCode <= 90)
		return keyCode + 32;
	if ((keyCode >= 48 && keyCode <= 57) || keyCode == 32 || keyCode == 13 || keyCode == 27 || keyCode == 8 || keyCode == 9)
		return keyCode;
	return 0;
}

static void key_event(const char *type, uint32_t keyCode)
{
	Any ev = make("KeyboardEvent", 5, (Any[]){any_str(type), any_bool(true), any_bool(false), any_num(char_code(keyCode)), any_num(keyCode)});
	Any focus = dyn_get(stage, "focus");
	Any target = focus.tag == ANY_T_OBJ ? focus : stage;
	dyn_callv(target, "dispatchEvent", 1, &ev);
}

/* the object a mouse event at (x, y) goes to: the top-most one there (DisplayObjectContainer.
   mouseTargetAt), else the stage; the event bubbles up to the stage from it (Flixel listens there) */
static Any mouse_target(Number x, Number y)
{
	Any t = dyn_callv(stage, "mouseTargetAt", 2, (Any[]){any_num(x), any_num(y)});
	return t.tag == ANY_T_OBJ ? t : stage;
}

static void mouse_event(Any target, const char *type, Number x, Number y, bool down)
{
	Any local = dyn_callv(target, "globalToLocal", 1, (Any[]){any_point(Point_alloc(x, y))});
	Any lx = local.tag == ANY_T_OBJ || local.tag == ANY_T_POINT ? dyn_get(local, "x") : any_num(x);
	Any ly = local.tag == ANY_T_OBJ || local.tag == ANY_T_POINT ? dyn_get(local, "y") : any_num(y);
	Any ev = make("MouseEvent", 5, (Any[]){any_str(type), any_bool(true), any_bool(false), lx, ly});
	dyn_set(ev, "stageX", any_num(x));
	dyn_set(ev, "stageY", any_num(y));
	dyn_set(ev, "buttonDown", any_bool(down));
	dyn_callv(target, "dispatchEvent", 1, &ev);
}

static Any downTarget;  /* the object the stylus went down on: CLICK only when it comes up on it too */
static Number lastX, lastY;
static bool pointerSet;      /* pointX / pointY are where the stylus was; before that the middle of the stage */
static Number pointX, pointY; /* the pointer (for a mouse-button key line without a label) */

uint32_t Flash_stateHash(void)
{
	uint32_t h = 2166136261u ^ Math_random_where();
	Any s = Flash_flixelState();
	const char *name = s.tag == ANY_T_OBJ ? any_className(s) : NULL;
	for (; name != NULL && *name; name++)
		h = (h ^ (uint8_t)*name) * 16777619u;
	return h;
}

Any Flash_flixelState(void)
{
	static const As3Class *flxg;
	static bool looked, hasState, hasGame;
	if (!looked) {
		looked = true;
		flxg = as3_class_named("FlxG");
		if (flxg != NULL) {
			hasState = dyn_has(any_class(flxg), any_str("state"));
			hasGame = dyn_has(any_class(flxg), any_str("_game"));
		}
	}
	if (!hasState)
		return ANY_NULL;
	/* Flixel 2.x: the `state` getter reads FlxG._game, null until FlxGame is made (a preloader) */
	if (hasGame && dyn_get(any_class(flxg), "_game").tag != ANY_T_OBJ)
		return ANY_NULL;
	Any s = dyn_get(any_class(flxg), "state");
	return s.tag == ANY_T_OBJ ? s : ANY_NULL;
}

/* does a key line count now: no state, or FlxG.state is of its class */
static bool line_active(const FlashKey *k)
{
	if (k->state == NULL)
		return true;
	const As3Class *klass = as3_class_named(k->state);
	Any s = Flash_flixelState();
	return klass != NULL && s.tag == ANY_T_OBJ && as3_is(s.u.p, klass);
}

static Any member(Any o, const char *name)
{
	return o.tag == ANY_T_OBJ && dyn_has(o, any_str(name)) ? dyn_get(o, name) : ANY_UNDEF;
}

static Number num_member(Any o, const char *name, Number otherwise)
{
	Any v = member(o, name);
	return v.tag == ANY_T_NUM ? v.u.n : otherwise;
}

/* a Flixel button (an object whose `label` has this `text`) in the group tree under o (`members`) */
static Any find_button(Any o, const char *label, int depth)
{
	if (o.tag != ANY_T_OBJ || depth > 8)
		return ANY_NULL;
	Any l = member(o, "label");
	if (l.tag == ANY_T_OBJ) {
		Any text = member(l, "text");
		if (text.tag == ANY_T_STR && as3_streq(text.u.s, label))
			return o;
	}
	Any m = member(o, "members");
	if (m.tag == ANY_T_OBJ && as3_is_list_class(((const As3Object *)m.u.p)->klass)) {
		As3List *list = m.u.p;
		for (int32_t i = 0; i < list->length; i++) {
			Any b = find_button(LIST_AT(list, i), label, depth + 1);
			if (b.tag == ANY_T_OBJ)
				return b;
		}
	}
	return ANY_NULL;
}

/* where on the stage the middle of the Flixel button with this label is; false when there is none */
static bool button_point(const char *label, Number *x, Number *y)
{
	Any b = find_button(Flash_flixelState(), label, 0);
	if (b.tag != ANY_T_OBJ)
		return false;
	const As3Class *flxg = as3_class_named("FlxG");
	Any g = any_class(flxg);
	Number gameW = num_member(g, "width", Flash_stageW);
	Number zoom = gameW > 0 ? Flash_stageW / gameW : 1;
	Any camera = member(g, "camera");
	Any scroll = camera.tag == ANY_T_OBJ ? member(camera, "scroll") : member(g, "scroll");
	Any factor = member(b, "scrollFactor");
	Number sx = num_member(scroll, "x", 0) * num_member(factor, "x", 1), sy = num_member(scroll, "y", 0) * num_member(factor, "y", 1);
	*x = (num_member(b, "x", 0) - sx + num_member(b, "width", 0) / 2) * zoom;
	*y = (num_member(b, "y", 0) - sy + num_member(b, "height", 0) / 2) * zoom;
	return true;
}

/* is keyCode down with these buttons: any line of it that counts now. label: the line's label
   (FLASH_KEY_MOUSE lines) */
static bool key_down(uint32_t buttons, uint32_t keyCode, const char **label)
{
	for (int i = 0; i < FLASH_MAX_KEYS && Flash_keyMap[i].button; i++)
		if (Flash_keyMap[i].keyCode == keyCode && (buttons & Flash_keyMap[i].button) && line_active(&Flash_keyMap[i])) {
			if (label)
				*label = Flash_keyMap[i].label;
			return true;
		}
	return false;
}

static uint32_t keysDown[FLASH_MAX_KEYS]; /* key codes that are down (sent keyDown), 0-terminated */

/* where the pointer is while nothing touches the screen (DisplayObject.pointerX starts there too) */
#define FLASH_POINTER_AWAY (-10000.0)

void Flash_input(uint32_t buttons, bool touching, int touchX, int touchY)
{
	/* the key codes of the map, each once, with all the buttons that make it: made again only when the
	   map changed. Every frame searched the earlier lines for each line (155 lines a frame in Snailiad)
	   and every line for each code, pressed or not (audit 2026-11-26). */
	static FlashKey seen[FLASH_MAX_KEYS];
	static uint32_t codes[FLASH_MAX_KEYS], codeButtons[FLASH_MAX_KEYS];
	static int codeCount = -1;
	if (codeCount < 0 || memcmp(seen, Flash_keyMap, sizeof seen) != 0) {
		memcpy(seen, Flash_keyMap, sizeof seen);
		codeCount = 0;
		for (int i = 0; i < FLASH_MAX_KEYS && Flash_keyMap[i].button; i++) {
			uint32_t code = Flash_keyMap[i].keyCode;
			int c = 0;
			while (c < codeCount && codes[c] != code)
				c++;
			if (c == codeCount)
				codes[codeCount] = code, codeButtons[codeCount++] = 0;
			codeButtons[c] |= Flash_keyMap[i].button;
		}
	}
	for (int c = 0; c < codeCount; c++) {
		uint32_t code = codes[c];
		if (code == FLASH_KEY_MOUSE)
			continue;
		int at = 0;
		while (at < FLASH_MAX_KEYS - 1 && keysDown[at] && keysDown[at] != code)
			at++;
		bool before = keysDown[at] == code, now = (buttons & codeButtons[c]) != 0 && key_down(buttons, code, NULL);
		if (now && !before) {
			key_event("keyDown", code);
			keysDown[at] = code;
		} else if (!now && before) {
			key_event("keyUp", code);
			for (; at < FLASH_MAX_KEYS - 1 && keysDown[at]; at++)
				keysDown[at] = keysDown[at + 1];
		}
	}
	/* the mouse button (a FLASH_KEY_MOUSE line): at the pointer, or on the Flixel button of its label */
	const char *label = NULL;
	bool mouseButton = key_down(buttons, FLASH_KEY_MOUSE, &label);
	lastButtons = buttons;
	if (bottomOwn)
		touching = false; /* the game's own lower screen (port_hooks.h): the stylus is not on the stage */
	/* the lower screen shows the stage fitted to it: lower screen -> stage */
	Number s, ox, oy;
	Flash_fitBottom(&s, &ox, &oy);
	Number sx = (touchX - ox) / s, sy = (touchY - oy) / s;
	if (!pointerSet)
		pointX = Flash_stageW / 2, pointY = Flash_stageH / 2;
	if (touching) {
		pointerSet = true;
		pointX = sx, pointY = sy;
	} else if (mouseButton) {
		/* a button that is the mouse button: a click where the pointer is, or (from the frame it goes
		   down) on the Flixel button of its label; it comes up where it went down */
		Number bx = pointX, by = pointY;
		if (lastTouching)
			bx = lastX, by = lastY;
		else if (label != NULL && !button_point(label, &bx, &by))
			mouseButton = false; /* no such button now */
		touching = mouseButton;
		sx = bx, sy = by;
	}
	const As3Class *display = as3_class_named("DisplayObject");
	if (touching && display != NULL) {
		dyn_set(any_class(display), "pointerX", any_num(sx));
		dyn_set(any_class(display), "pointerY", any_num(sy));
	}
	if (touching && !lastTouching) {
		downTarget = mouse_target(sx, sy);
		mouse_event(downTarget, "mouseDown", sx, sy, true);
	} else if (touching)
		mouse_event(mouse_target(sx, sy), "mouseMove", sx, sy, true);
	else if (lastTouching) {
		/* the stylus has left the screen: where it was last */
		Any up = mouse_target(lastX, lastY);
		mouse_event(up, "mouseUp", lastX, lastY, false);
		if (up.u.p == downTarget.u.p)
			mouse_event(up, "click", lastX, lastY, false);
		downTarget = ANY_NULL;
		/* a touch screen has no pointer between touches: off the stage, so a cursor the game draws
		   at the mouse (Flixel's FlxG.mouse.show) is not on the screen (AGENTS.md: no mouse pointer) */
		if (display != NULL) {
			dyn_set(any_class(display), "pointerX", any_num(FLASH_POINTER_AWAY));
			dyn_set(any_class(display), "pointerY", any_num(FLASH_POINTER_AWAY));
		}
	}
	if (touching)
		lastX = sx, lastY = sy;
	lastTouching = touching;
}

static void render_into(BitmapData *target, Number s, Number ox, Number oy);

/* ---- the top-screen window (Flash_game.focus) ------------------------------------------------ */

static bool windowOn;
static Number windowX = -1, windowY = -1; /* top-left corner of the window in the stage */

static int window_w(void) { return Flash_stageW < FLASH_SCREEN_W ? Flash_stageW : FLASH_SCREEN_W; }
static int window_h(void) { return Flash_stageH < FLASH_SCREEN_H ? Flash_stageH : FLASH_SCREEN_H; }

/* the point to keep in view, in stage pixels: the middle of FlxG.state.<object> (through the
   Flixel camera: x, scroll, zoom when the program has them), else the middle of the stage */
static void focus_point(Number *fx, Number *fy)
{
	*fx = Flash_stageW / 2.0, *fy = Flash_stageH / 2.0;
	const As3Class *klass = as3_class_named(Flash_game.focus.state);
	Any s = Flash_flixelState();
	if (klass == NULL || s.tag != ANY_T_OBJ || !as3_is(s.u.p, klass))
		return;
	Any o = member(s, Flash_game.focus.object);
	if (o.tag != ANY_T_OBJ)
		return;
	Number x = num_member(o, "x", 0) + num_member(o, "width", 0) / 2;
	Number y = num_member(o, "y", 0) + num_member(o, "height", 0) / 2 + Flash_game.focus.dy;
	const As3Class *flxg = as3_class_named("FlxG");
	Any cam = flxg != NULL ? member(any_class(flxg), "camera") : ANY_UNDEF;
	if (cam.tag == ANY_T_OBJ) {
		Number zoom = num_member(cam, "zoom", 1);
		Any scroll = member(cam, "scroll");
		x = num_member(cam, "x", 0) + (x - num_member(scroll, "x", 0)) * zoom;
		y = num_member(cam, "y", 0) + (y - num_member(scroll, "y", 0)) * zoom;
	}
	*fx = x, *fy = y;
}

/* once a frame: the window glides towards the focus point (at most 4 pixels a frame) */
static void window_update(void)
{
	windowOn = Flash_game.focus.state != NULL && (Flash_stageW > FLASH_SCREEN_W || Flash_stageH > FLASH_SCREEN_H);
	if (!windowOn)
		return;
	int w = window_w(), h = window_h();
	Number fx, fy;
	focus_point(&fx, &fy);
	Number tx = fx - w / 2.0, ty = fy - h / 2.0;
	if (tx > Flash_stageW - w) tx = Flash_stageW - w;
	if (ty > Flash_stageH - h) ty = Flash_stageH - h;
	if (tx < 0) tx = 0;
	if (ty < 0) ty = 0;
	if (windowX < 0) { /* the first frame: there at once */
		windowX = tx;
		windowY = ty;
	}
	Number dx = tx - windowX, dy = ty - windowY;
	windowX += dx > 4 ? 4 : dx < -4 ? -4 : dx;
	windowY += dy > 4 ? 4 : dy < -4 ? -4 : dy;
	windowX = floor(windowX + 0.5);
	windowY = floor(windowY + 0.5);
}

/* the GPU path: the stage into the stage picture, recorded (Gpu_screen); the views of the frame */
static void gpu_stage(void)
{
	Gpu_recording = true;
	BitmapData_fillRect(stagePicture, Rectangle_new(0, 0, Flash_stageW, Flash_stageH), 0xFF000000u | stageColor);
	render_into(stagePicture, 1, 0, 0);
	Gpu_recording = false;
	/* the scene is the stage at the size the top screen shows it (never larger than the stage): every
	   draw lands at its final size, and a large stage needs no large texture (480x540 -> 213x240) */
	Number s, ox, oy;
	Flash_fit(&s, &ox, &oy);
	if (s > 1)
		s = 1;
	/* the top-screen window: the scene is the whole stage 1:1, the GPU player shows the window of it */
	Port_windowed = windowOn;
	Port_windowX = windowOn ? (int)windowX : 0;
	Port_windowY = windowOn ? (int)windowY : 0;
	Port_viewCount = 1;
	Port_views[0] = (PortView){NULL, 0, 0, (float)s, (float)ceil(Flash_stageW * s), (float)ceil(Flash_stageH * s), {1, 1, 1, 1}};
	Port_sceneW = (int)ceil(Flash_stageW * s);
	Port_sceneH = (int)ceil(Flash_stageH * s);
	Number sb, bx, by;
	Flash_fitBottom(&sb, &bx, &by);
	Port_mirrorScale = (float)(sb / s), Port_mirrorX = (float)bx, Port_mirrorY = (float)by;
	if (Flash_gpuReference) /* PC: the canvases (GPU surfaces) and the stage picture as the GPU draws them */
		Gpu_playSoftwareView(&Gpu_list, stagePicture, NULL, false, true);
}

void Flash_active(bool on)
{
	Any arg = any_bool(on);
	dyn_callv(stage, "setActive", 1, &arg);
}

Number Flash_frameRate(void)
{
	Any r = dyn_get(stage, "frameRate");
	Number fps = r.tag == ANY_T_NUM ? r.u.n : 0;
	return fps >= 1 && fps <= 1000 ? fps : 30;
}

/* the game's own lower screen, after its frame (port_hooks.h). On the GPU path the hook draws into the
   lower screen's view: its rectangles are recorded fills and its texts copies of cached text pictures,
   played by the platform (Flash_bottomView). A CPU picture redrawn every frame cost Mode 5.5 ms of its
   frame on the 3DS (Azahar, 2026-11-27: 45 fps instead of 60). The PC plays the view into bottomPicture. */
static void bottom_frame(void)
{
	PortHooks_frame++;
	if (bottomPicture == NULL)
		bottomPicture = BitmapData_new(FLASH_BOTTOM_W, FLASH_BOTTOM_H, false, 0xFF000000u);
	if (Flash_gpu && bottomView == NULL) {
		bottomView = BitmapData_new(FLASH_BOTTOM_W, FLASH_BOTTOM_H, false, 0xFF000000u);
		bottomView->gpuView = true;
	}
	uint64_t t0 = Flash_profClock ? Flash_profClock() : 0;
	int32_t dx = Stereo_dx;
	Stereo_dx = 0;
	if (Flash_gpu) {
		Gpu_recording = true;
		bottomOwn = PortHooks_drawBottom(bottomView);
		Gpu_recording = false;
		if (bottomOwn && Flash_gpuReference) /* PC: the picture the console shows, for frame_N_bottom.png */
			Gpu_playSoftwareView(&Gpu_list, bottomPicture, bottomView, false, false);
	} else
		bottomOwn = PortHooks_drawBottom(bottomPicture);
	Stereo_dx = dx;
	if (Flash_profClock)
		Flash_bottomUs += Flash_profClock() - t0;
}

BitmapData *Flash_bottom(void)
{
	return bottomOwn ? bottomPicture : NULL;
}

BitmapData *Flash_bottomView(void)
{
	return bottomOwn && Flash_gpu ? bottomView : NULL;
}

void PortHooks_rect(BitmapData *dst, int x, int y, int w, int h, uint32_t color)
{
	if ((color >> 24) == 0xFF)
		BitmapData_fillRect(dst, Rectangle_new(x, y, w, h), color);
	else if ((color >> 24) && Gpu_records(dst))
		Gpu_fillBlend(dst, Rectangle_new(x, y, w, h), color);
	else if (color >> 24) {
		for (int yy = y < 0 ? 0 : y; yy < y + h && yy < dst->height; yy++)
			for (int xx = x < 0 ? 0 : x; xx < x + w && xx < dst->width; xx++)
				BitmapData_setPixel32(dst, xx, yy, BitmapData_blendOver(color, BitmapData_getPixel32(dst, xx, yy), dst->transparent));
	}
}

/* text pictures of PortHooks_text on a GPU view: the last TEXT_CACHE lines drawn (a lower screen shows the
   same words frame after frame; a number that changes makes a new one, the oldest is dropped) */
#define TEXT_CACHE 48
static struct {
	char text[96];
	char font[48];
	int size;
	uint32_t color, used;
	BitmapData *pic;
} textCache[TEXT_CACHE];

static BitmapData *text_picture(const char *font, int size, const char *line, int width, int lineH, uint32_t color)
{
	static uint32_t clock;
	clock++;
	int oldest = 0;
	for (int i = 0; i < TEXT_CACHE; i++) {
		if (textCache[i].pic != NULL && textCache[i].size == size && textCache[i].color == color &&
			!strcmp(textCache[i].font, font) && !strcmp(textCache[i].text, line)) {
			textCache[i].used = clock;
			return textCache[i].pic;
		}
		if (textCache[i].used < textCache[oldest].used)
			oldest = i;
	}
	if (width <= 0 || lineH <= 0 || strlen(line) >= sizeof textCache[0].text || strlen(font) >= sizeof textCache[0].font)
		return NULL;
	BitmapData *pic = BitmapData_new(width + 2, lineH + 2, true, 0);
	bool was = Gpu_recording;
	Gpu_recording = false;
	TextRender_drawText(pic, font, size, line, 0, 0, color & 0xFFFFFFu, 1, 0, 0, 1, 0, 0, 1, 1, 1, (color >> 24) / 255.0, 0, 0, 0, 0);
	Gpu_recording = was;
	strcpy(textCache[oldest].text, line);
	strcpy(textCache[oldest].font, font);
	textCache[oldest].size = size;
	textCache[oldest].color = color;
	textCache[oldest].used = clock;
	textCache[oldest].pic = pic;
	return pic;
}

void PortHooks_text(BitmapData *dst, int x, int y, int w, const char *text, int size, uint32_t color, const char *align,
	const char *font)
{
	if (text == NULL)
		return;
	if (font == NULL)
		font = "system";
	int lineH = TextRender_lineHeight(font, size);
	while (*text) {
		const char *end = strchr(text, '\n');
		size_t n = end ? (size_t)(end - text) : strlen(text);
		char line[256];
		if (n >= sizeof line)
			n = sizeof line - 1;
		memcpy(line, text, n);
		line[n] = 0;
		int width = 0;
		for (size_t k = 0; k < n; k++)
			width += TextRender_advance(font, size, (unsigned char)line[k]);
		int lx = x;
		if (align != NULL && !strcmp(align, "center"))
			lx = x + (w - width) / 2;
		else if (align != NULL && !strcmp(align, "right"))
			lx = x + w - width;
		if (Gpu_records(dst)) {
			/* a GPU view: the line's picture, drawn once and kept, copied in (one recorded command) */
			BitmapData *pic = text_picture(font, size, line, width, lineH, color);
			if (pic != NULL)
				BitmapData_copyPixels(dst, pic, Rectangle_new(0, 0, pic->width, pic->height), Point_new(lx, y), true);
		} else
			TextRender_drawText(dst, font, size, line, lx, y, color & 0xFFFFFFu, 1, 0, 0, 1, 0, 0, 1, 1, 1, (color >> 24) / 255.0, 0, 0, 0, 0);
		y += lineH;
		if (end == NULL)
			break;
		text = end + 1;
	}
}

void Flash_frame(void)
{
	Stereo_dx = 0; /* a throw out of a draw skips its Stereo_leave */
	if (Flash_gpu) {
		Gpu_beginFrame(stagePicture); /* a new, empty display list */
		/* the layer bitmaps of the last frame may be used again: here, before the game's own draws (a
		   vector shape drawn into a GPU-recorded camera buffer uses one too, DisplayObject.drawContent);
		   the stage drawn after it must not take the same ones */
		const As3Class *display = as3_class_named("DisplayObject");
		dyn_callv(any_class(display), "layersBegin", 0, NULL);
		Gpu_recording = true;
	}
	dyn_callv(stage, "enterFrame", 0, NULL);
	window_update();
	if (Flash_gpu) {
		Gpu_recording = false;
		gpu_stage();
	}
	bottom_frame();
	/* between frames: SOUND_COMPLETE of the sounds that ended (flash.media.SoundChannel, when the program has it) */
	const As3Class *channel = as3_class_named("SoundChannel");
	if (channel != NULL)
		dyn_callv(any_class(channel), "poll", 0, NULL);
}

static void render_into(BitmapData *target, Number s, Number ox, Number oy)
{
	/* the same two Arrays again while s, ox, oy stay (the renderer never writes into them): two new
	   ones every frame were 33 000 in Snailiad's play (audit 2026-11-26) */
	static As3List *m, *ct;
	static Number ms = -1, mx, my;
	if (m == NULL || ms != s || mx != ox || my != oy) {
		if (m == NULL) {
			as3_gc_add_root(&m, sizeof m);
			as3_gc_add_root(&ct, sizeof ct);
			ct = LIST(any_num(1), any_num(1), any_num(1), any_num(1), any_num(0), any_num(0), any_num(0), any_num(0));
		}
		m = LIST(any_num(s), any_num(0), any_num(0), any_num(s), any_num(ox), any_num(oy));
		ms = s, mx = ox, my = oy;
	}
	dyn_callv(stage, "renderTree", 3, (Any[]){any_raw(target), any_obj(m), any_obj(ct)});
}

/* StageScaleMode.SHOW_ALL: the whole stage, as large as fits a w x h screen, centred */
static void fit(int w, int h, Number *scale, Number *ox, Number *oy)
{
	Number s = (Number)w / Flash_stageW;
	if ((Number)h / Flash_stageH < s)
		s = (Number)h / Flash_stageH;
	*scale = s;
	*ox = floor((w - Flash_stageW * s) / 2);
	*oy = floor((h - Flash_stageH * s) / 2);
}

void Flash_fit(Number *scale, Number *ox, Number *oy)
{
	if (windowOn) {
		/* the top-screen window: 1:1, the window's corner at the middle of the screen */
		*scale = 1;
		*ox = (FLASH_SCREEN_W - window_w()) / 2 - windowX;
		*oy = (FLASH_SCREEN_H - window_h()) / 2 - windowY;
		return;
	}
	fit(FLASH_SCREEN_W, FLASH_SCREEN_H, scale, ox, oy);
}

void Flash_fitBottom(Number *scale, Number *ox, Number *oy)
{
	fit(FLASH_BOTTOM_W, FLASH_BOTTOM_H, scale, ox, oy);
}

BitmapData *Flash_render(void)
{
	if (screen == NULL)
		screen = BitmapData_new(FLASH_SCREEN_W, FLASH_SCREEN_H, false, 0xFF000000u);
	Number s, ox, oy;
	Flash_fit(&s, &ox, &oy);
	if (Flash_gpu) {
		/* the stage picture (played by Flash_frame on the PC) scaled as the GPU shows it (smooth) */
		BitmapData_fillRect(screen, Rectangle_new(0, 0, FLASH_SCREEN_W, FLASH_SCREEN_H), 0xFF000000u);
		Matrix m = {s, 0, 0, s, ox, oy};
		BitmapData_draw(screen, stagePicture, &m, NULL, NULL, NULL, s != floor(s));
		return screen;
	}
	Number w = Flash_stageW * s, h = Flash_stageH * s;
	BitmapData_fillRect(screen, Rectangle_new(0, 0, FLASH_SCREEN_W, FLASH_SCREEN_H), 0xFF000000u);
	BitmapData_fillRect(screen, Rectangle_new(ox, oy, ceil(w), ceil(h)), 0xFF000000u | stageColor);
	render_into(screen, s, ox, oy);
	return screen;
}

BitmapData *Flash_renderRight(void)
{
	static BitmapData *right, *rightStage;
	if (!Flash_gpu)
		return NULL;
	if (right == NULL)
		right = BitmapData_new(FLASH_SCREEN_W, FLASH_SCREEN_H, false, 0xFF000000u);
	if (rightStage == NULL || rightStage->width != Flash_stageW || rightStage->height != Flash_stageH)
		rightStage = BitmapData_new(Flash_stageW, Flash_stageH, false, 0xFF000000u);
	BitmapData_fillRect(rightStage, Rectangle_new(0, 0, Flash_stageW, Flash_stageH), 0xFF000000u | stageColor);
	Gpu_playSoftware(&Gpu_list, rightStage, true);
	Number s, ox, oy;
	Flash_fit(&s, &ox, &oy);
	BitmapData_fillRect(right, Rectangle_new(0, 0, FLASH_SCREEN_W, FLASH_SCREEN_H), 0xFF000000u);
	Matrix m = {s, 0, 0, s, ox, oy};
	BitmapData_draw(right, rightStage, &m, NULL, NULL, NULL, s != floor(s));
	return right;
}

BitmapData *Flash_stagePicture(void)
{
	if (Flash_gpu)
		return stagePicture; /* drawn by Flash_frame */
	if (stagePicture == NULL)
		stagePicture = BitmapData_new(Flash_stageW, Flash_stageH, false, 0xFF000000u);
	BitmapData_fillRect(stagePicture, Rectangle_new(0, 0, Flash_stageW, Flash_stageH), 0xFF000000u | stageColor);
	render_into(stagePicture, 1, 0, 0);
	return stagePicture;
}

/* ---- Flash_command: tests that drive the game by AS3 names ---------------------------------------- */

uint32_t Flash_commandFrame;

/* the value of a path: Class.member.member... (false when a part is missing; quiet: say nothing) */
static bool path_value(const char *path, Any *out, bool quiet)
{
	char buf[200];
	snprintf(buf, sizeof buf, "%s", path);
	char *part = buf, *dot = strchr(part, '.');
	if (dot != NULL)
		*dot = 0;
	const As3Class *k = as3_class_named(part);
	if (k == NULL) {
		if (!quiet)
			fprintf(stderr, "script: no class %s (%s)\n", part, path);
		return false;
	}
	Any v = any_class(k);
	while (dot != NULL) {
		part = dot + 1;
		dot = strchr(part, '.');
		if (dot != NULL)
			*dot = 0;
		if (v.tag != ANY_T_OBJ && v.tag != ANY_T_CLASS) {
			if (!quiet)
				fprintf(stderr, "script: %s: null before .%s\n", path, part);
			return false;
		}
		if (part[0] >= '0' && part[0] <= '9') {
			/* an index: FlxG.state.members.3.x (an Array, a Vector, an object with numeric keys) */
			v = dyn_index(v, any_num(atof(part)));
			continue;
		}
		if (!dyn_has(v, any_str(part))) {
			if (!quiet)
				fprintf(stderr, "script: %s: no member %s\n", path, part);
			return false;
		}
		v = dyn_get(v, part);
	}
	*out = v;
	return true;
}

/* the object a path's last member belongs to, and that member's name */
static bool path_owner(const char *path, Any *owner, const char **member, bool quiet)
{
	static char head[200];
	const char *dot = strrchr(path, '.');
	if (dot == NULL || (size_t)(dot - path) >= sizeof head)
		return false;
	memcpy(head, path, (size_t)(dot - path));
	head[dot - path] = 0;
	*member = dot + 1;
	return path_value(head, owner, quiet) && (owner->tag == ANY_T_OBJ || owner->tag == ANY_T_CLASS);
}

/* one value of a command; *rest moves past it */
static Any command_value(const char **rest)
{
	const char *s = *rest;
	while (*s == ' ')
		s++;
	char tok[200];
	size_t n = 0;
	if (*s == '"') {
		s++;
		while (*s && *s != '"' && n < sizeof tok - 1)
			tok[n++] = *s++;
		if (*s == '"')
			s++;
		tok[n] = 0;
		*rest = s;
		return any_str(as3_strdup(tok));
	}
	while (*s && *s != ' ' && n < sizeof tok - 1)
		tok[n++] = *s++;
	tok[n] = 0;
	*rest = s;
	if (strcmp(tok, "true") == 0 || strcmp(tok, "false") == 0)
		return any_bool(tok[0] == 't');
	if (strcmp(tok, "null") == 0)
		return ANY_NULL;
	if (strncmp(tok, "new:", 4) == 0)
		return make(tok + 4, 0, NULL);
	if (tok[0] == '@') {
		Any v = ANY_UNDEF;
		path_value(tok + 1, &v, false);
		return v;
	}
	char *end;
	double d = strtod(tok, &end);
	if (end != tok && *end == 0)
		return any_num(d);
	return any_str(as3_strdup(tok));
}

static const char *next_word(const char **rest, char *word, size_t size)
{
	const char *s = *rest;
	while (*s == ' ')
		s++;
	size_t n = 0;
	while (*s && *s != ' ' && n < size - 1)
		word[n++] = *s++;
	word[n] = 0;
	*rest = s;
	return word;
}

void Flash_command(const char *command)
{
	char verb[16], path[200];
	const char *rest = command;
	next_word(&rest, verb, sizeof verb);
	bool quiet = verb[0] && verb[strlen(verb) - 1] == '?';
	if (quiet)
		verb[strlen(verb) - 1] = 0;
	if (strcmp(verb, "log") == 0) {
		/* {path} -> the value there */
		char out[400];
		size_t n = 0;
		for (const char *s = rest; *s == ' '; s++)
			rest = s + 1;
		for (const char *s = rest; *s && n < sizeof out - 1;) {
			const char *close = *s == '{' ? strchr(s, '}') : NULL;
			if (close == NULL) {
				out[n++] = *s++;
				continue;
			}
			char p[200];
			snprintf(p, sizeof p, "%.*s", (int)(close - s - 1), s + 1);
			Any v = ANY_UNDEF;
			const char *text = path_value(p, &v, true) ? (v.tag == ANY_T_OBJ ? any_className(v) : any_String(v)) : "none";
			n += (size_t)snprintf(out + n, sizeof out - n, "%s", text ? text : "none");
			if (n >= sizeof out)
				n = sizeof out - 1;
			s = close + 1;
		}
		out[n] = 0;
		fprintf(stderr, "SCRIPT %u %s\n", (unsigned)Flash_commandFrame, out);
		fflush(stderr);
		return;
	}
	next_word(&rest, path, sizeof path);
	if (strcmp(verb, "ifis") == 0 || strcmp(verb, "ifnot") == 0) {
		char cls[64];
		next_word(&rest, cls, sizeof cls);
		Any v = ANY_UNDEF;
		const As3Class *k = as3_class_named(cls);
		bool is = path_value(path, &v, true) && v.tag == ANY_T_OBJ && k != NULL && as3_is(v.u.p, k);
		if (is == (verb[2] == 'i'))
			Flash_command(rest);
		return;
	}
	Any owner;
	const char *member;
	if (!path_owner(path, &owner, &member, quiet)) {
		if (!quiet)
			fprintf(stderr, "script: %s %s: not found\n", verb, path);
		return;
	}
	if (strcmp(verb, "set") == 0) {
		dyn_set(owner, member, command_value(&rest));
	} else if (strcmp(verb, "call") == 0) {
		Any args[8];
		int argc = 0;
		while (argc < 8) {
			while (*rest == ' ')
				rest++;
			if (*rest == 0)
				break;
			args[argc++] = command_value(&rest);
		}
		dyn_callv(owner, member, argc, args);
	} else
		fprintf(stderr, "script: unknown command %s\n", verb);
}

static void dump(Any o, int depth)
{
	if (o.tag != ANY_T_OBJ)
		return;
	const As3Class *k = ((As3Object *)o.u.p)->klass;
	fprintf(stderr, "%*s%s x=%g y=%g sx=%g visible=%d\n", depth * 2, "", k ? k->name : "?", any_to_num(dyn_get(o, "x")),
		any_to_num(dyn_get(o, "y")), any_to_num(dyn_get(o, "scaleX")), any_to_bool(dyn_get(o, "visible")));
	if (strcmp(k->name, "Bitmap") == 0) {
		Any b = dyn_get(o, "bitmapData");
		const BitmapData *bd = (b.tag == ANY_T_RAW || b.tag == ANY_T_OBJ) ? (const BitmapData *)b.u.p : NULL;
		if (bd == NULL)
			fprintf(stderr, "%*s  bitmapData tag %d\n", depth * 2, "", (int)b.tag);
		if (bd != NULL) {
			BITMAP_PIXELS(bd);
			uint32_t lit = 0;
			for (int32_t i = 0; i < bd->width * bd->height; i++)
				if ((bd->pixels[i] & 0xFFFFFFu) != 0)
					lit++;
			fprintf(stderr, "%*s  bitmapData %dx%d, %u non-black pixels\n", depth * 2, "", bd->width, bd->height, lit);
		}
	}
	if (!dyn_has(o, any_str("numChildren")))
		return;
	int n = (int)any_to_num(dyn_get(o, "numChildren"));
	for (int i = 0; i < n; i++)
		dump(dyn_callv(o, "getChildAt", 1, (Any[]){any_num(i)}), depth + 1);
}

void Flash_dumpTree(void)
{
	dump(stage, 0);
}
