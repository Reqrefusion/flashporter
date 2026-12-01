/* The sound backend as plain functions (no structs): what flash.media of the AS3 library
 * (tools/as2c/lib/flash/media, declared in tools/as2c/lib_native/flash/media/SoundBackend.as) calls.
 * Implemented in flash/sound_backend.c on top of the platform backend (flash/media.h: FlashMediaBackend_*;
 * platform/3ds/media.c: NDSP; platform/host/media.c: timing only). */
#ifndef FLASHPORTER_SOUND_BACKEND_H
#define FLASHPORTER_SOUND_BACKEND_H
#include "../as3/as3.h"

/* an embedded sound file (its embed path); -1 when it cannot be read */
int32_t SoundBackend_load(const char *embedName);
bool SoundBackend_exists(const char *embedName); /* the file (or its .dsp / .pcm) is there */
Number SoundBackend_length(int32_t sound); /* milliseconds */
/* a voice playing the sound, or -1 when none is free */
int32_t SoundBackend_play(int32_t sound, Number startTimeMs, int32_t loops, Number volume, Number pan);
void SoundBackend_stop(int32_t voice);
void SoundBackend_setTransform(int32_t voice, Number volume, Number pan);
Number SoundBackend_position(int32_t voice);
bool SoundBackend_finished(int32_t voice);
/* SoundMixer.soundTransform.volume: every sound */
void SoundBackend_setMasterVolume(Number volume);

#endif
