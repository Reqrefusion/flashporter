/* The program's global variables for the memory collector (as3/as3gc.c) on the PC. In a file of
 * its own: windows.h defines names (Rectangle...) that clash with the engine's. */
#include <stddef.h>
#include <stdint.h>

void as3_gc_add_root(const void *start, size_t bytes);

#ifdef _WIN32
#include <windows.h>

void host_gc_roots(void)
{
	/* every writable section of the .exe: .data (with the zero-filled part) and others */
	HMODULE m = GetModuleHandleA(NULL);
	IMAGE_DOS_HEADER *dos = (IMAGE_DOS_HEADER *)m;
	IMAGE_NT_HEADERS *nt = (IMAGE_NT_HEADERS *)((char *)m + dos->e_lfanew);
	IMAGE_SECTION_HEADER *s = IMAGE_FIRST_SECTION(nt);
	for (unsigned i = 0; i < nt->FileHeader.NumberOfSections; i++)
		if ((s[i].Characteristics & IMAGE_SCN_MEM_WRITE) && !(s[i].Characteristics & IMAGE_SCN_MEM_EXECUTE)) {
			as3_gc_add_root((char *)m + s[i].VirtualAddress, s[i].Misc.VirtualSize);
		}
}
#else
extern char __data_start[], _end[];

void host_gc_roots(void)
{
	as3_gc_add_root(__data_start, (size_t)(_end - __data_start));
}
#endif
