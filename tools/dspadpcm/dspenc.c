/* dspenc: raw PCM16 (little endian, interleaved, 1 or 2 channels) -> a .dsp sound file of a translated game.
   Built and run by tools/port.py (assets); the encoder is grok.c (gc-dspadpcm-encode, MIT).

   usage: dspenc <in.raw> <channels> <rate> <out.dsp>

   Why: sounds were raw PCM16 mono 22050 Hz, 294 MB of the 374 MB of all games' romfs, and every sound
   under 512 KB was kept in the 16 MB linear heap once played. DSP-ADPCM is played by the 3DS's DSP itself
   (NDSP_FORMAT_MONO_ADPCM, no CPU time) and is 8 bytes per 14 samples: 3.5 times smaller than PCM16, which
   pays for 32 kHz and stereo music (2026-11-23).

   The .dsp file (little endian), read by platform/3ds/media.c and platform/host/media.c:
     0  "DSPA"
     4  u32 version (1)
     8  u32 rate (Hz)
    12  u32 samples (per channel)
    16  u32 channels (1 or 2)
    20  u32 ctxStep: frames between two saved decoder states (64 frames = 896 samples)
    24  u32 ctxCount (per channel) = ceil(frames / ctxStep), frames = ceil(samples / 14)
    28  u32 dataBytes (per channel) = frames * 8
    32  per channel: s16 coefs[16]
        per channel: ctxCount x { u16 index (the frame's header byte), s16 history0 (last sample before
                     the frame), s16 history1 (the one before), u16 0 }
        per channel: dataBytes of DSP-ADPCM frames
   A wave buffer may start at any saved state (its frame, with that ndspAdpcmData): streaming chunks and
   loops never depend on the DSP keeping its state from one buffer to the next. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

void DSPCorrelateCoefs(const short *source, int samples, short *coefsOut);
void DSPEncodeFrame(short pcmInOut[16], int sampleCount, unsigned char adpcmOut[8], const short coefsIn[8][2]);

#define CTX_STEP 64

static void put32(FILE *f, uint32_t v)
{
	unsigned char b[4] = {(unsigned char)v, (unsigned char)(v >> 8), (unsigned char)(v >> 16), (unsigned char)(v >> 24)};
	fwrite(b, 1, 4, f);
}

static void put16(FILE *f, uint16_t v)
{
	unsigned char b[2] = {(unsigned char)v, (unsigned char)(v >> 8)};
	fwrite(b, 1, 2, f);
}

int main(int argc, char **argv)
{
	if (argc != 5) {
		fprintf(stderr, "usage: dspenc <in.raw> <channels> <rate> <out.dsp>\n");
		return 2;
	}
	int channels = atoi(argv[2]);
	uint32_t rate = (uint32_t)strtoul(argv[3], NULL, 10);
	if (channels < 1 || channels > 2 || rate == 0) {
		fprintf(stderr, "dspenc: bad channels / rate\n");
		return 2;
	}
	FILE *in = fopen(argv[1], "rb");
	if (in == NULL) {
		perror(argv[1]);
		return 1;
	}
	fseek(in, 0, SEEK_END);
	long bytes = ftell(in);
	fseek(in, 0, SEEK_SET);
	uint32_t samples = (uint32_t)(bytes / 2 / channels);
	short *pcm = malloc((size_t)samples * (size_t)channels * sizeof(short) + 2);
	if (pcm == NULL || fread(pcm, sizeof(short) * (size_t)channels, samples, in) != samples) {
		fprintf(stderr, "dspenc: cannot read %s\n", argv[1]);
		return 1;
	}
	fclose(in);

	uint32_t frames = (samples + 13) / 14;
	uint32_t ctxCount = (frames + CTX_STEP - 1) / CTX_STEP;
	uint32_t dataBytes = frames * 8;
	short coefs[2][16];
	uint16_t *ctx[2];
	unsigned char *data[2];
	short *mono = malloc((size_t)(frames * 14 + 1) * sizeof(short));
	for (int c = 0; c < channels; c++) {
		ctx[c] = calloc((size_t)ctxCount * 4 + 1, sizeof(uint16_t));
		data[c] = calloc((size_t)dataBytes + 1, 1);
		if (mono == NULL || ctx[c] == NULL || data[c] == NULL) {
			fprintf(stderr, "dspenc: out of memory\n");
			return 1;
		}
		memset(mono, 0, (size_t)(frames * 14 + 1) * sizeof(short));
		for (uint32_t i = 0; i < samples; i++)
			mono[i] = pcm[(size_t)i * (size_t)channels + (size_t)c];
		DSPCorrelateCoefs(mono, (int)samples, coefs[c]);
		short hist[16] = {0}; /* [0] = the sample before last, [1] = the last (decoded) sample */
		for (uint32_t f = 0; f < frames; f++) {
			uint32_t first = f * 14;
			int count = samples - first < 14 ? (int)(samples - first) : 14;
			for (int s = 0; s < 14; s++)
				hist[2 + s] = s < count ? mono[first + (uint32_t)s] : 0;
			short h0 = hist[1], h1 = hist[0];
			DSPEncodeFrame(hist, count, &data[c][f * 8], (const short (*)[2])coefs[c]);
			if (f % CTX_STEP == 0) {
				uint16_t *e = &ctx[c][(f / CTX_STEP) * 4];
				e[0] = data[c][f * 8];
				e[1] = (uint16_t)h0;
				e[2] = (uint16_t)h1;
				e[3] = 0;
			}
			hist[0] = hist[count];     /* the decoded samples are the history of the next frame */
			hist[1] = hist[count + 1];
		}
	}

	FILE *out = fopen(argv[4], "wb");
	if (out == NULL) {
		perror(argv[4]);
		return 1;
	}
	fwrite("DSPA", 1, 4, out);
	put32(out, 1);
	put32(out, rate);
	put32(out, samples);
	put32(out, (uint32_t)channels);
	put32(out, CTX_STEP);
	put32(out, ctxCount);
	put32(out, dataBytes);
	for (int c = 0; c < channels; c++)
		for (int k = 0; k < 16; k++)
			put16(out, (uint16_t)coefs[c][k]);
	for (int c = 0; c < channels; c++)
		for (uint32_t k = 0; k < ctxCount * 4; k++)
			put16(out, ctx[c][k]);
	for (int c = 0; c < channels; c++)
		fwrite(data[c], 1, dataBytes, out);
	if (fclose(out) != 0) {
		perror(argv[4]);
		return 1;
	}
	return 0;
}
