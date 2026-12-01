#include "script.h"
#include "buttons.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct Event {
	uint32_t frame;
	int kind; /* 0 btn, 1 touch, 2 circle, 3 do, 4 clock */
	uint32_t button;
	bool down;
	int x, y;
	float cx, cy;
	char *text; /* do: the command */
} Event;

/* grown as needed: a recorded play has a clock line every frame (36 000 in ten minutes) */
static Event *events;
static int eventCount, eventNext, eventCap;

static bool add_event(const Event *e)
{
	if (eventCount == eventCap) {
		int cap = eventCap ? eventCap * 2 : 1024;
		Event *grown = realloc(events, (size_t)cap * sizeof *grown);
		if (grown == NULL)
			return false;
		events = grown, eventCap = cap;
	}
	events[eventCount++] = *e;
	return true;
}

double Script_seed = -1;
float Script_slider = -1;
uint32_t Script_freeze;
int64_t Script_random = -1;
bool Script_realtime;
bool Script_gpuProf;
void (*Script_doHook)(const char *command);

static uint32_t button_bit(const char *name)
{
	static const struct {
		const char *name;
		uint32_t bit;
	} table[] = {
		{"A", PORT_BTN_A}, {"B", PORT_BTN_B}, {"X", PORT_BTN_X}, {"Y", PORT_BTN_Y}, {"L", PORT_BTN_L}, {"R", PORT_BTN_R},
		{"ZL", PORT_BTN_ZL}, {"ZR", PORT_BTN_ZR}, {"UP", PORT_BTN_UP}, {"DOWN", PORT_BTN_DOWN}, {"LEFT", PORT_BTN_LEFT},
		{"RIGHT", PORT_BTN_RIGHT}, {"SELECT", PORT_BTN_SELECT}, {"START", PORT_BTN_START},
	};
	for (size_t i = 0; i < sizeof table / sizeof table[0]; i++)
		if (strcmp(table[i].name, name) == 0)
			return table[i].bit;
	fprintf(stderr, "script: unknown button %s\n", name);
	return 0;
}

int Script_load(const char *path)
{
	FILE *f = fopen(path, "r");
	if (!f)
		return -1;
	char line[400];
	for (int i = 0; i < eventCount; i++)
		free(events[i].text);
	eventCount = eventNext = 0;
	while (fgets(line, sizeof line, f)) {
		Event e = {0};
		char kind[16] = "", a[24] = "", b[24] = "";
		double v;
		unsigned u;
		if (line[0] == '#')
			continue;
		if (sscanf(line, "seed %lf", &v) == 1) {
			Script_seed = v;
			continue;
		}
		if (sscanf(line, "slider %lf", &v) == 1) {
			Script_slider = (float)v;
			continue;
		}
		if (sscanf(line, "freeze %u", &u) == 1) {
			Script_freeze = u;
			continue;
		}
		if (sscanf(line, "random %u", &u) == 1) {
			Script_random = u;
			continue;
		}
		if (sscanf(line, "realtime %u", &u) == 1) {
			Script_realtime = u != 0;
			continue;
		}
		if (sscanf(line, "gpu_prof %u", &u) == 1) {
			Script_gpuProf = u != 0;
			continue;
		}
		int at = 0;
		if (sscanf(line, "%u do %n", &u, &at) == 1 && at > 0) {
			size_t n = strlen(line + at);
			while (n > 0 && (line[at + n - 1] == '\n' || line[at + n - 1] == '\r'))
				n--;
			e.frame = u;
			e.kind = 3;
			e.text = malloc(n + 1);
			if (e.text == NULL)
				continue;
			memcpy(e.text, line + at, n);
			e.text[n] = 0;
			if (!add_event(&e))
				free(e.text);
			continue;
		}
		int got = sscanf(line, "%u %15s %23s %23s", &u, kind, a, b);
		if (got < 3)
			continue;
		e.frame = u;
		if (strcmp(kind, "btn") == 0) {
			e.kind = 0;
			e.button = button_bit(a);
			e.down = strcmp(b, "down") == 0;
		} else if (strcmp(kind, "touch") == 0) {
			e.kind = 1;
			e.down = strcmp(a, "up") != 0;
			e.x = atoi(a);
			e.y = atoi(b);
		} else if (strcmp(kind, "circle") == 0) {
			e.kind = 2;
			e.cx = (float)atof(a);
			e.cy = (float)atof(b);
		} else if (strcmp(kind, "clock") == 0) {
			e.kind = 4;
			e.x = atoi(a);
		} else
			continue;
		add_event(&e);
	}
	fclose(f);
	return eventCount;
}

void Script_apply(uint32_t frame, ScriptState *state)
{
	while (eventNext < eventCount && events[eventNext].frame <= frame) {
		Event *e = &events[eventNext++];
		if (e->kind == 0)
			state->buttons = e->down ? (state->buttons | e->button) : (state->buttons & ~e->button);
		else if (e->kind == 1) {
			state->touching = e->down;
			if (e->down) {
				state->touchX = e->x;
				state->touchY = e->y;
			}
		} else if (e->kind == 2) {
			state->circleX = e->cx;
			state->circleY = e->cy;
		} else if (e->kind == 4) {
			state->clockSet = true;
			state->clockMs = e->x;
		} else if (Script_doHook != NULL)
			Script_doHook(e->text);
	}
}
