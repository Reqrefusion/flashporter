/* The sound backend of the platform (platform/3ds/media.c: NDSP; platform/host/media.c: silent, timing
   only), used by flash/sound_backend.c. SOUND_COMPLETE: FlashMediaBackend_finished, polled every frame. */
#ifndef FLASHPORTER_FLASH_MEDIA_H
#define FLASHPORTER_FLASH_MEDIA_H
#include "../as3/as3.h"

/* ---- backend interface (implemented in platform/) ----------------------- */
/* music on/off (sounds whose embed name contains "/music/" or "music") and master volume 0..1;
   after changing either, call FlashMediaBackend_refreshMix() */
extern bool FlashMediaBackend_musicEnabled;
extern Number FlashMediaBackend_masterVolume;
void FlashMediaBackend_refreshMix(void);
int FlashMediaBackend_load(const char *embedName, Number *lengthMs);
/* a sound the program made (16-bit samples, the channels' taken in turn, this machine's byte order): copied. It is
   given back some time after it has played (a program that plays it again makes it again). -1: no room */
int FlashMediaBackend_fromPcm(const int16_t *pcm, uint32_t samples, int channels, uint32_t rate, Number *lengthMs);
int FlashMediaBackend_play(int soundId, Number startTimeMs, int32_t loops, Number volume, Number pan);
void FlashMediaBackend_stop(int voice);
void FlashMediaBackend_setTransform(int voice, Number volume, Number pan);
Number FlashMediaBackend_position(int voice);
/* true once the voice has played to the end of its last loop */
bool FlashMediaBackend_finished(int voice);

#endif
