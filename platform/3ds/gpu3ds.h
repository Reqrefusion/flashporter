/* GPU player of the display list (see gpu.c in this folder). Used only by platform/flash/main_3ds.c. */
#ifndef FLASHPORTER_GPU3DS_H
#define FLASHPORTER_GPU3DS_H
#include <citro3d.h>
#include "../common/gpuview.h"

/* once, after C2D_Init. false = no video memory: the program falls back to CPU drawing */
bool Gpu3ds_init(void);
/* every frame BEFORE C3D_FrameBegin: makes the scene textures fit the game picture (Port_sceneW/H) */
void Gpu3ds_prepare(void);
/* inside C3D_FrameBegin/End: plays the list recorded by the last Port_frame.
   game = true: into the scene textures (left eye, and right eye when Port_stereo).
   bottomView != NULL: the commands of that view (Port_bottom) into the lower screen's picture. */
void Gpu3ds_render(const GpuList *list, bool game, const BitmapData *bottomView);
/* diagnosis (autotest "gpu_dump N"): the lower screen shows every GPU surface instead (Gpu3ds_present with
   mirror false), side by side, each scaled to fit its cell */
extern bool Gpu3ds_showSurfaces;
/* shows the scene on the top screen and, on the lower screen, either the lower screen's own
   picture or (mirror = true, PORT_BOTTOM_MIRROR) the scene again.
   Can be called without Gpu3ds_render: the last pictures stay (pause). */
void Gpu3ds_present(C3D_RenderTarget *top, C3D_RenderTarget *topRight, C3D_RenderTarget *bottom, bool stretch, bool mirror);
extern uint32_t Gpu3ds_uploadedBytes;
void Gpu3ds_textureReport(char *out, size_t size); /* the live textures (linear memory) by size, the 8 largest */
extern int Gpu3ds_targetSwitches; /* render target switches */
extern int Gpu3ds_frameRestarts; /* GX queue emptied in the middle of a frame (too many target switches) */
extern u64 Gpu3ds_restartWaitTicks; /* CPU ticks spent waiting for the GPU in those restarts (runtime.log) */
extern uint32_t Gpu3ds_diag[4];
/* the player's CPU time per frame since the last call, by eye and kind of work ("slot ms/commands"), then
   starts counting again (runtime.log). Measured only while Gpu3ds_profiling (autotest "gpu_prof 1"): it
   costs about 1 ms a frame */
extern bool Gpu3ds_profiling;
void Gpu3ds_profReport(char *out, size_t size);

#endif
