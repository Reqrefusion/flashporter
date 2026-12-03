/* sound_backend.h on top of the platform backend (FlashMediaBackend_*, media.h). Built for every game
   (the AS3 library has Sound / SoundChannel, whose names
   belong to the AS3 library there). */
#include <stdio.h>
#include "media.h"
#include "sound_backend.h"

/* the backend's settings (media.h): music on, full volume; the platform changes them */
bool FlashMediaBackend_musicEnabled = true;
Number FlashMediaBackend_masterVolume = 1.0;

/* ---- sound_backend.h: the backend for flash.media written in AS3 (tools/as2c/lib/flash/media) ---- */

enum { BACKEND_SOUNDS = 1024 };
static Number backendLength[BACKEND_SOUNDS];

int32_t SoundBackend_load(const char *embedName)
{
	static bool skipped;
	if (!skipped) { /* numbers: no block (as3/as3gc.c) */
		skipped = true;
		as3_gc_skip_root(backendLength, sizeof backendLength);
	}
	Number length = 0;
	int id = FlashMediaBackend_load(embedName, &length);
	if (id >= 0 && id < BACKEND_SOUNDS) {
		backendLength[id] = length;
	}
	return id;
}

/* Sound.load(URL): a file the game names that is not there is IOErrorEvent.IO_ERROR, not COMPLETE.
   The backends keep such a sound as a silent one (an [Embed] without converted audio, the tests), so
   load cannot tell (audit EKT-06, 2026-11-25). The converted file (.dsp / .pcm) or the file itself. */
bool SoundBackend_exists(const char *embedName)
{
	extern const char *Embed_root;
	static const char *const ext[] = {".dsp", ".pcm", ""};
	if (embedName == NULL) {
		return false;
	}
	const char *rel = embedName;
	while (rel[0] == '.' && rel[1] == '/')
		rel += 2;
	if (rel[0] == '/') {
		rel++;
	}
	for (int i = 0; i < 3; i++) {
		char path[600];
		snprintf(path, sizeof path, "%s/%s%s", Embed_root, rel, ext[i]);
		FILE *f = fopen(path, "rb");
		if (f != NULL) {
			fclose(f);
			return true;
		}
	}
	return false;
}

Number SoundBackend_length(int32_t sound)
{
	return sound >= 0 && sound < BACKEND_SOUNDS ? backendLength[sound] : 0;
}

int32_t SoundBackend_play(int32_t sound, Number startTimeMs, int32_t loops, Number volume, Number pan)
{
	return sound < 0 ? -1 : FlashMediaBackend_play(sound, startTimeMs, loops, volume, pan);
}

void SoundBackend_stop(int32_t voice)
{
	if (voice >= 0) {
		FlashMediaBackend_stop(voice);
	}
}

void SoundBackend_setTransform(int32_t voice, Number volume, Number pan)
{
	if (voice >= 0) {
		FlashMediaBackend_setTransform(voice, volume, pan);
	}
}

Number SoundBackend_position(int32_t voice)
{
	return voice >= 0 ? FlashMediaBackend_position(voice) : 0;
}

bool SoundBackend_finished(int32_t voice)
{
	return voice < 0 || FlashMediaBackend_finished(voice);
}

void SoundBackend_setMasterVolume(Number volume)
{
	FlashMediaBackend_masterVolume = volume;
	FlashMediaBackend_refreshMix();
}
