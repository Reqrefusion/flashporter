/* AS3 runtime for code translated by tools/as2c (see as3rt.h). */
#include "as3rt.h"
#ifdef AS3_ALLOC_STATS
#undef List_new
#undef List_of
#undef List_sized
const char *as3_list_file;
int as3_list_line;
/* an Array's blocks under the line that made it (as3rt.h AS3_LIST_SITE) */
#define LIST_ALLOC(size) (as3_list_file ? as3_alloc_at((size), as3_list_file, as3_list_line) : as3_alloc(size))
#define ITEMS_ALLOC(size) (as3_alloc_site_of(as3_list_file ? as3_list_file : __FILE__, as3_list_file ? as3_list_line : __LINE__), \
	as3_gc_alloc((size), AS3_GC_ANYS))
#define SHORTS_ALLOC(size) (as3_alloc_site_of(as3_list_file ? as3_list_file : __FILE__, as3_list_file ? as3_list_line : __LINE__), \
	as3_gc_alloc((size), AS3_GC_ATOMIC))
#else
#define LIST_ALLOC(size) as3_alloc(size)
#define ITEMS_ALLOC(size) as3_gc_alloc((size), AS3_GC_ANYS)
#define SHORTS_ALLOC(size) as3_gc_alloc((size), AS3_GC_ATOMIC)
#endif
#include <stdarg.h>
#include <ctype.h>
#include <time.h>

static As3Class builtinMade[32]; /* as3_builtin_class: the classes without a C class object */
static int builtinMadeCount;
#define LIST_LENGTH_MAX 0x08000000u /* the longest list (2^27 items, 1 GB of items): List_setLength */

const As3Class As3List_class = {"Array", NULL, NULL};
const As3Class As3Dict_class = {"Object", NULL, NULL};
const As3Class As3Closure_class = {"Function", NULL, NULL};
const As3Class As3Xml_class = {"XML", NULL, NULL};
/* As3Bytes_class: as3/bytes.c */

const As3ClassInfo *As3_reflectTable;
const As3InterfaceInfo *As3_interfaceTable;
const As3StaticInfo *As3_staticTable;
void (*As3_stepHook)(const char *what);
bool As3_traceOn;
void *As3_traceFile;

void as3_trace(const char *text)
{
	fprintf(As3_traceFile ? (FILE *)As3_traceFile : stdout, "%s\n", text ? text : "null");
}

/* ---- diagnostics ------------------------------------------------------------------------ */

void as3_warn(const char *what, const char *detail)
{
	/* each text once: a problem in update() would otherwise print 60 lines a second */
	static const char *seen[256];
	static int count;
	for (int i = 0; i < count; i++)
		if (seen[i] == detail || strcmp(seen[i], detail) == 0) {
			return;
		}
	if (count < 256) {
		seen[count++] = as3_strdup(detail);
	}
	fprintf(stderr, "as3: %s: %s\n", what, detail);
}

/* a class by its name: the program's (game/gen/classes.c As3_classTable, the translated library too) */

const As3Class *as3_class_named(const char *name)
{
	extern const As3Class *const As3_classTable[];
	if (name == NULL) {
		return NULL;
	}
	/* by a hash of the name: the platform looks up FlxG, DisplayObject, the state... every frame, and a
	   walk of the ~800 classes with strcmp was ~10 % of Snailiad's frame on the 3DS (2026-11-22) */
	enum { BUCKETS = 4096 };
	static const As3Class *table[BUCKETS];
	static bool built;
	if (!built) {
		built = true;
		as3_gc_skip_root(table, sizeof table); /* class tables: no block (as3gc.c) */
		for (int i = 0; As3_classTable[i] != NULL; i++) {
			uint32_t h = 2166136261u;
			for (const unsigned char *p = (const unsigned char *)As3_classTable[i]->name; *p; p++)
				h = (h ^ *p) * 16777619u;
			for (uint32_t k = h & (BUCKETS - 1), n = 0; n < BUCKETS; k = (k + 1) & (BUCKETS - 1), n++)
				if (table[k] == NULL) {
					table[k] = As3_classTable[i];
					break;
				} else if (strcmp(table[k]->name, As3_classTable[i]->name) == 0) {
					break; /* the first of a name wins, as the walk did */
				}
		}
	}
	{
		uint32_t h = 2166136261u;
		for (const unsigned char *p = (const unsigned char *)name; *p; p++)
			h = (h ^ *p) * 16777619u;
		for (uint32_t k = h & (BUCKETS - 1), n = 0; n < BUCKETS && table[k] != NULL; k = (k + 1) & (BUCKETS - 1), n++)
			if (strcmp(table[k]->name, name) == 0) {
				return table[k];
			}
		for (int i = 0; As3_classTable[i] != NULL; i++) /* more classes than the table holds: the walk */
			if (i >= BUCKETS / 2 && strcmp(As3_classTable[i]->name, name) == 0) {
				return As3_classTable[i];
			}
	}
	/* a full name, as Flash takes it: "mx.core.FlexVersion" or "mx.core::FlexVersion" (the class
	   objects carry the simple name) */
	const char *simple = strstr(name, "::") ? strstr(name, "::") + 2 : strrchr(name, '.') ? strrchr(name, '.') + 1 : NULL;
	if (simple != NULL && *simple) {
		return as3_class_named(simple);
	}
	return NULL;
}
As3Try *as3_tryTop;
int32_t as3_argc = -1;
const Any *as3_argv;
#if defined(__SANITIZE_ADDRESS__)
void __sanitizer_print_stack_trace(void);
#endif

void as3_throw(Any error)
{
	/* AS3_TRACE_THROWS=1 (PC): every thrown error, also the ones a try/catch takes: an error caught
	   and ignored can leave a constructor half done without any other sign */
	static int traceThrows = -1;
	if (traceThrows < 0) {
		const char *e = getenv("AS3_TRACE_THROWS");
		traceThrows = e != NULL ? atoi(e) : 0;
	}
	if (traceThrows) {
		fprintf(stderr, "as3: throw %s%s\n", any_String(error), as3_tryTop != NULL ? " (caught)" : "");
#if defined(__SANITIZE_ADDRESS__)
		/* AS3_TRACE_THROWS=2 with the address sanitizer (port.py debug): where it was thrown */
		if (traceThrows == 2) {
			__sanitizer_print_stack_trace();
		}
#endif
	}
	As3Try *t = as3_tryTop;
	if (t != NULL) {
		as3_tryTop = t->outer;
		t->error = error;
		longjmp(t->jb, 1);
	}
	fflush(stdout); /* what the program printed before the error */
	fprintf(stderr, "as3: uncaught error: %s\n", any_String(error));
	if (as3_problemHook != NULL) {
		as3_problemHook("error", any_String(error));
	}
	abort();
}

Any as3_make_error(const char *type, const char *message, int32_t id);

/* FFDec's push / pop of a decompiled expression (emit.py): a list of any depth, rooted once. It had 64
   places: a 65th value was lost, its pop cleared place 0, and the root was added again each time the
   stack became non-empty (code scan KS-43, pool check @dstack) */
static As3List *dstack;
static As3Dict *globalObject;

void as3_dstack_push(Any v)
{
	if (dstack == NULL) {
		dstack = List_new();
		as3_gc_add_root(&dstack, sizeof dstack);
	}
	List_push(dstack, v);
}

Any as3_dstack_pop(void)
{
	return dstack != NULL && dstack->length > 0 ? List_pop(dstack) : ANY_UNDEF;
}

Any as3_global(void)
{
	if (globalObject == NULL) {
		as3_gc_add_root(&globalObject, sizeof globalObject);
		globalObject = Dict_new();
	}
	return any_obj(globalObject);
}

/* a name no source of the program defines (as2c: emit.py undefined_name): Flash Player's answer */
Any as3_undefined_name(const char *name)
{
	as3_throw(as3_make_error("ReferenceError", AS3_CAT("Error #1065: Variable ", name, " is not defined."), 1065));
	return ANY_UNDEF;
}

void as3_null_error(void)
{
	as3_throw(as3_make_error("TypeError", "Error #1009: Cannot access a property or method of a null object reference.", 1009));
}

Any as3_make_error(const char *type, const char *message, int32_t id)
{
	/* the class translated from tools/as2c/lib (Error.as...), found by name; a text when the program has none */
	const As3Class *c = as3_class_named(type);
	if (c != NULL) {
		return as3_newv(c, 2, (Any[]){any_str(message), any_num(id)});
	}
	return any_str(AS3_CAT(type, ": ", message));
}

bool as3_error_is(Any error, const char *type)
{
	if (strcmp(type, "Error") == 0) {
		return true;
	}
	const char *text = any_to_str(error);
	size_t n = strlen(type);
	return text != NULL && strncmp(text, type, n) == 0 && (text[n] == ':' || text[n] == 0);
}

const As3Class *as3_getDefinitionByName(const char *name)
{
	const As3Class *c = name != NULL ? as3_class_named(name) : NULL;
	if (c == NULL && name != NULL) {
		/* the runtime's own top-level classes, which have no class object in the table (code scan KS-30) */
		static const char *const builtin[] = {"Object", "String", "Number", "int", "uint", "Boolean", "Array",
			"Function", "XML", "XMLList", "Class", NULL};
		for (int i = 0; builtin[i] != NULL; i++)
			if (strcmp(name, builtin[i]) == 0) {
				c = as3_builtin_class(builtin[i]);
			}
	}
	if (c == NULL) {
		as3_throw(as3_make_error("ReferenceError", AS3_CAT("Error #1065: Variable ", name ? name : "null", " is not defined."), 1065));
	}
	return c;
}

int32_t As3_fixedClockMs = -1;

int32_t as3_getTimer(void)
{
	if (As3_fixedClockMs >= 0) {
		return As3_fixedClockMs;
	}
#ifdef __3DS__
	/* newlib's clock() does not advance on the 3DS: a busy wait on getTimer() never ended there (the
	   as2c test T_Globals hung). The system tick runs at 268 111 856 Hz. */
	extern uint64_t svcGetSystemTick(void);
	return (int32_t)(svcGetSystemTick() / 268111u);
#else
	return (int32_t)((double)clock() * 1000.0 / CLOCKS_PER_SEC);
#endif
}

/* ---- numbers and strings ---------------------------------------------------------------- */

/* THE SHARED NUMBER STRINGS "0".."4095" (a string never changes): one block each, made when first asked.
   Snailiad's mini map names 240 animations of each of its 572 cells "0".."239" (137k strings, 3DS out of
   memory, 2026-11-22); a tile map's CSV is a million such pieces (split). A string that is one of them
   also gives its number back without being read (as3_str_num: Number(piece) of a CSV, 2026-11-26). */
enum { SMALL_NUMS = 4096, SMALL_NUM_SIZE = 5 };
static char smallNum[SMALL_NUMS][SMALL_NUM_SIZE];

static const char *small_num_str(int v)
{
	char *s = smallNum[v];
	if (s[0] == 0) {
		static bool skipped;
		if (!skipped) { /* digits: no block (as3gc.c) */
			skipped = true;
			as3_gc_skip_root(smallNum, sizeof smallNum);
		}
		snprintf(s, SMALL_NUM_SIZE, "%d", v);
	}
	return s;
}

/* the number of s when s is one of the shared number strings (its first byte), else -1 */
static inline int small_num_of(const char *s)
{
	uintptr_t off = (uintptr_t)s - (uintptr_t)smallNum[0]; /* below the table: wraps to more than its size */
	if (off >= sizeof smallNum) {
		return -1;
	}
	uintptr_t v = off / SMALL_NUM_SIZE;
	return v * SMALL_NUM_SIZE == off ? (int)v : -1;
}

const char *as3_num_str(Number n)
{
	/* Number.prototype.toString (ECMA-262 9.8.1): the shortest digits that read back as the same double,
	   written without an exponent from 1e-6 to below 1e21, else d.ddde+N / d.ddde-N; -0 is "0". Before,
	   -0 printed "-0" and exponents had two digits ("1.3e-07" for 1.3e-7): found by gen_fuzz.py. */
	if (n >= 0 && n < SMALL_NUMS) { /* (NaN fails both) */
		int i = (int)n;
		if ((Number)i == n) {
			return small_num_str(i); /* 0 and -0: "0" */
		}
	}
	if (isnan(n)) {
		return "NaN";
	}
	if (isinf(n)) {
		return n > 0 ? "Infinity" : "-Infinity";
	}
	if (n == 0) {
		return "0";
	}
	/* a whole number below 2^53 is just its digits (what the search below finds, up to 17 snprintf calls) */
	if (n == floor(n) && fabs(n) < 9007199254740992.0) {
		char w[24];
		snprintf(w, sizeof w, "%lld", (long long)n);
		return as3_strdup(w);
	}
	char e[40], digits[24], b[48];
	Number a = fabs(n);
	for (int p = 0; p <= 16; p++) {
		snprintf(e, sizeof e, "%.*e", p, a);
		if (strtod(e, NULL) == a) {
			break;
		}
	}
	int k = 0;
	const char *q = e;
	for (; *q != 0 && *q != 'e'; q++)
		if (*q >= '0' && *q <= '9') {
			digits[k++] = *q;
		}
	while (k > 1 && digits[k - 1] == '0')
		k--;
	digits[k] = 0;
	int x = *q == 'e' ? atoi(q + 1) + 1 : 1; /* the value is 0.digits * 10^x */
	char *o = b;
	if (n < 0) {
		*o++ = '-';
	}
	if (k <= x && x <= 21) {
		memcpy(o, digits, (size_t)k);
		o += k;
		for (int i = k; i < x; i++)
			*o++ = '0';
	} else if (0 < x && x <= 21) {
		memcpy(o, digits, (size_t)x);
		o += x;
		*o++ = '.';
		memcpy(o, digits + x, (size_t)(k - x));
		o += k - x;
	} else if (-6 < x && x <= 0) {
		*o++ = '0';
		*o++ = '.';
		for (int i = 0; i < -x; i++)
			*o++ = '0';
		memcpy(o, digits, (size_t)k);
		o += k;
	} else {
		*o++ = digits[0];
		if (k > 1) {
			*o++ = '.';
			memcpy(o, digits + 1, (size_t)(k - 1));
			o += k - 1;
		}
		o += sprintf(o, "e%c%d", x - 1 >= 0 ? '+' : '-', abs(x - 1));
	}
	*o = 0;
	return as3_strdup(b);
}

const char *as3_bool_str(bool b)
{
	return b ? "true" : "false";
}

static const As3MethodInfo *find_method(const As3Class *klass, const char *name, const As3Class *scope);

static Any callv_this(Any f, Any thisArg, int argc, const Any *argv);

const char *as3_obj_str(const void *object)
{
	if (object == NULL) {
		return "null";
	}
	const As3Object *o = object;
	if (as3_is_list_class(o->klass)) {
		return List_toString(object);
	}
	if (o->klass == &As3Xml_class) {
		return Xml_toString(object);
	}
	if (as3_is_bytes_class(o->klass)) { /* String(new EmbeddedTextFile()): the text of the file */
		return As3Bytes_text((As3Bytes *)(uintptr_t)object);
	}
	if (o->klass == &As3Dict_class && Dict_has((const As3Dict *)object, "toString")) { /* {toString: function ...} */
		Any f = Dict_gets((As3Dict *)object, "toString");
		if (f.tag == ANY_T_OBJ && f.u.p != NULL && ((const As3Object *)f.u.p)->klass == &As3Closure_class) {
			const char *s = any_to_str(callv_this(f, any_obj(object), 0, NULL));
			return s != NULL ? s : "null";
		}
	}
	if (o->klass != &As3Dict_class && o->klass != &As3Closure_class && find_method(o->klass, "toString", AS3_SCOPE_PUBLIC) != NULL) {
		/* the class's own toString() (an Error: "RangeError: text"), as AS3's String(object) */
		const char *s = any_to_str(dyn_callv(any_obj(object), "toString", 0, NULL));
		return s ? s : "null";
	}
	return AS3_CAT("[object ", o->klass->name, "]");
}

/* Number(object), and an object in `<` or `+` with a number: AS3's ToPrimitive with the number hint, the class's
   valueOf() (a Date: its time), else its string read as a number (NaN for most objects, "5" for [5]). The
   address was taken for the number: `new Date(5) < new Date(6)` compared where the two were made (T_Date, false
   in a build with the collector's pool, 2026-11-27) */
Number as3_obj_num(const void *object)
{
	if (object == NULL) {
		return 0;
	}
	const As3Object *o = object;
	if (!as3_is_list_class(o->klass) && o->klass != &As3Xml_class && !as3_is_bytes_class(o->klass) && o->klass != &As3Dict_class &&
		o->klass != &As3Closure_class && find_method(o->klass, "valueOf", AS3_SCOPE_PUBLIC) != NULL) {
		Any v = dyn_callv(any_obj(object), "valueOf", 0, NULL);
		if (v.tag <= ANY_T_STR) { /* a primitive */
			return any_to_num(v);
		}
	}
	return as3_str_num(as3_obj_str(object));
}

Number as3_str_compare(const char *a, const char *b)
{
	if (a != NULL && b != NULL) {
		int c = strcmp(a, b);
		return c < 0 ? -1 : c > 0 ? 1 : 0;
	}
	return as3_str_num(a) - as3_str_num(b);
}

Number as3_str_num(const char *s)
{
	if (s == NULL) {
		return 0; /* Number(null) */
	}
	int shared = small_num_of(s);
	if (shared >= 0) {
		return (Number)shared; /* one of "0".."4095": its number, unread */
	}
	while (*s == ' ' || *s == '\t' || *s == '\n' || *s == '\r')
		s++;
	if (*s == 0) {
		return 0; /* Number("") */
	}
	{
		/* plain whole numbers of up to 9 digits without strtod: a tile map is a million of them (Snailiad's
		   world map, 2026-11-26: strtod was a fifth of its 15 s setup on the 3DS). Anything else (a sign
		   other than one '-', a point, an exponent, more digits) takes the path below. */
		const char *p = s;
		bool neg = *p == '-';
		p += neg;
		int32_t v = 0, n = 0;
		while (*p >= '0' && *p <= '9' && n < 9)
			v = v * 10 + (*p++ - '0'), n++;
		const char *q = p;
		while (*q == ' ' || *q == '\t' || *q == '\n' || *q == '\r')
			q++;
		if (n > 0 && *q == 0 && !(*p >= '0' && *p <= '9') && *p != '.' && *p != 'e' && *p != 'E') {
			return neg ? -(Number)v : (Number)v; /* "-0": -0, as strtod */
		}
	}
	{
		/* a word is a number only as "Infinity" (strtod also reads "inf", "INF", "infinity": code scan KS-39) */
		const char *w = s + (*s == '+' || *s == '-');
		if ((*w >= 'a' && *w <= 'z') || (*w >= 'A' && *w <= 'Z')) {
			if (strncmp(w, "Infinity", 8) != 0) {
				return NAN;
			}
			const char *q = w + 8;
			while (*q == ' ' || *q == '\t' || *q == '\n' || *q == '\r')
				q++;
			return *q ? NAN : (*s == '-' ? -INFINITY : INFINITY);
		}
	}
	char *end;
	Number v = (s[0] == '0' && (s[1] == 'x' || s[1] == 'X')) ? (Number)strtoul(s, &end, 16) : strtod(s, &end);
	if (end == s) {
		return NAN;
	}
	while (*end == ' ' || *end == '\t' || *end == '\n' || *end == '\r')
		end++;
	return *end ? NAN : v;
}

const char *as3_num_toString(Number n, int32_t radix)
{
	/* Infinity and NaN are written as such in any radix; a whole number of any size digit by digit in
	   Number (the cast to uint64_t of Infinity or of 2^64 and more was undefined: (1/0).toString(16) gave
	   "8000000000000000", T_AuditLang). 1100 characters: the largest Number in base 2. */
	if (radix == 10 || radix < 2 || radix > 36 || n != floor(n) || isinf(n)) {
		return as3_num_str(n);
	}
	char b[1100];
	int i = sizeof b - 1;
	bool neg = n < 0;
	Number v = fabs(n);
	b[i] = 0;
	do {
		b[--i] = "0123456789abcdefghijklmnopqrstuvwxyz"[(int)fmod(v, (Number)radix)];
		v = floor(v / radix);
	} while (v > 0 && i > 1);
	if (neg) {
		b[--i] = '-';
	}
	return as3_strdup(b + i);
}

const char *as3_num_toFixed(Number n, int32_t digits)
{
	if (isnan(n) || fabs(n) >= 1e21) { /* ECMA-262 15.7.4.5: "1e+21", not 22 digits (code scan KS-40) */
		return as3_num_str(n);
	}
	char b[64];
	snprintf(b, sizeof b, "%.*f", digits < 0 ? 0 : digits > 20 ? 20 : digits, n);
	return as3_strdup(b);
}

const char *as3_fromCharCode(int32_t code)
{
	char b[5] = {0};
	uint32_t c = (uint32_t)code & 0xFFFFu; /* AS3: a UTF-16 unit (a surrogate stays alone: as3_surrogate_join) */
	if (c == 0) { /* U+0000: C0 80, so the C string does not end there (emit.py cstr) */
		b[0] = (char)0xC0, b[1] = (char)0x80;
	} else if (c < 0x80) {
		b[0] = (char)c;
	} else if (c < 0x800) {
		b[0] = (char)(0xC0 | (c >> 6)), b[1] = (char)(0x80 | (c & 63));
	} else {
		b[0] = (char)(0xE0 | (c >> 12)), b[1] = (char)(0x80 | ((c >> 6) & 63)), b[2] = (char)(0x80 | (c & 63));
	}
	return as3_strdup(b);
}

/* Strings are UTF-8 here, AS3 counts UTF-16 units: positions and lengths are UTF-16 units. A character
   of 1-3 bytes is one unit; a 4-byte one (outside the BMP: an emoji) is two, a surrogate pair. A position
   in the middle of such a pair cuts it: charAt / substring give the lone surrogate there (3-byte form,
   WTF-8), and joining a high and a low one makes the 4-byte character again (as3.h as3_surrogate_join).
   Before 2026-11-22 an emoji counted as one: every position after it was one off. */
#define UNITS_OF(c) ((((unsigned char)(c) & 0xC0) != 0x80) + ((unsigned char)(c) >= 0xF0))
/* Facts about a long string (>= 64 bytes), kept for the last few: its length in characters and bytes,
   and whether it is all ASCII (then a character position is its byte offset). Valid while the string
   pointer and as3_str_epoch are the same and the string still ends where it did. */
typedef struct StrInfo {
	const char *s;
	uint32_t epoch;
	int32_t chars, bytes;
	bool ascii;
	/* not ASCII: the last position found (byte_of_half), a character boundary. A loop over the
	   characters (charCodeAt(i), i = 0, 1, 2...) goes on from there instead of from the start: Snailiad's
	   save cipher was quadratic over its ciphered (not ASCII) text, 5-8 s on the 3DS (audit 2026-11-26) */
	int32_t curUnits, curByte;
} StrInfo;
static StrInfo strInfo[8];
static unsigned strInfoNext;

static const StrInfo *str_info(const char *s)
{
	for (int i = 0; i < 8; i++) {
		const StrInfo *f = &strInfo[i];
		if (f->s == s && f->epoch == as3_str_epoch && s[f->bytes] == 0 && s[f->bytes - 1] != 0) {
			return f;
		}
	}
	int32_t bytes = 0, chars = 0;
	bool ascii = true;
	for (const unsigned char *p = (const unsigned char *)s; *p != 0; p++, bytes++) {
		chars += UNITS_OF(*p);
		ascii = ascii && *p < 0x80;
	}
	if (bytes < 64) {
		return NULL;
	}
	StrInfo *f = &strInfo[strInfoNext++ % 8];
	f->s = s, f->epoch = as3_str_epoch, f->chars = chars, f->bytes = bytes, f->ascii = ascii;
	f->curUnits = 0, f->curByte = 0;
	return f;
}

/* as3_strlen of a string past its first 64 bytes: the characters from s on (s = start + 64) */
int32_t as3_str_long_length(const char *s)
{
	const StrInfo *f = str_info(s - 64);
	if (f != NULL) {
		/* the first 64 bytes were counted by the caller */
		int32_t head = 0;
		for (int i = 0; i < 64; i++)
			head += UNITS_OF(s[i - 64]);
		return f->chars - head;
	}
	int32_t n = 0;
	for (; *s != 0; s++)
		n += UNITS_OF(*s);
	return n;
}

/* byte offset of UTF-16 unit number `units`; *half: that unit is the low half of the 4-byte
   character at the offset (may be NULL: then such a position is the character after it) */
static int32_t byte_of_half(const char *s, int32_t units, bool *half)
{
	if (half != NULL) {
		*half = false;
	}
	StrInfo *from = NULL;
	int32_t b = 0, asked = units;
	if (units > 64) {
		StrInfo *f = (StrInfo *)str_info(s);
		if (f != NULL && f->ascii) {
			return units < f->bytes ? units : f->bytes;
		}
		if (f != NULL) {
			from = f;
			if (f->curUnits <= units) {
				b = f->curByte, units -= f->curUnits;
			}
		}
	}
	while (units > 0 && s[b] != 0) {
		int32_t start = b;
		bool wide = (unsigned char)s[b] >= 0xF0;
		b++;
		while (((unsigned char)s[b] & 0xC0) == 0x80)
			b++;
		units -= wide ? 2 : 1;
		if (units < 0) { /* the position is between the two halves of this character */
			if (half == NULL) {
				return b;
			}
			*half = true;
			return start;
		}
	}
	if (from != NULL && units == 0) {
		from->curUnits = asked, from->curByte = b; /* a character boundary: the next call may go on from here */
	}
	return b;
}

static int32_t byte_of(const char *s, int32_t units)
{
	return byte_of_half(s, units, NULL);
}

static int32_t char_of(const char *s, int32_t bytes) /* UTF-16 unit number of byte offset `bytes` */
{
	if (bytes > 64) {
		const StrInfo *f = str_info(s);
		if (f != NULL && f->ascii) {
			return bytes < f->bytes ? bytes : f->bytes;
		}
	}
	int32_t n = 0;
	for (int32_t b = 0; b < bytes && s[b] != 0; b++)
		n += UNITS_OF(s[b]);
	return n;
}

/* the code point of the 4-byte character at p, and its two UTF-16 halves written as 3-byte forms */
static uint32_t wide_code(const unsigned char *p)
{
	return ((p[0] & 0x07u) << 18) | ((p[1] & 0x3Fu) << 12) | ((p[2] & 0x3Fu) << 6) | (p[3] & 0x3Fu);
}

static void put_surrogate(char *out, uint32_t unit)
{
	out[0] = (char)0xED, out[1] = (char)(0x80 | ((unit >> 6) & 63)), out[2] = (char)(0x80 | (unit & 63));
}

/* a copy of n bytes (positions found by the C code itself, not AS3 character positions) */
static const char *bytes_dup(const char *p, size_t n)
{
	char *out = as3_alloc_atomic(n + 1);
	memcpy(out, p, n);
	return out;
}

/* A text built piece by piece, in one block that doubles when it is full: log(n) copies instead of one
   of everything so far per piece. `s = AS3_CAT(s, piece)` in a loop was quadratic: Snailiad's save
   (its XML written out twice, String.fromCharCode.apply for the Base64 text) made ~2200 strings of
   ~5 KB in one frame, 11 MB, and the 3DS ran out of memory at the save point in Mare Carelina
   (2026-11-22). The block is a collector block (an exception thrown by a piece's toString leaks
   nothing); it is the finished string itself. */
typedef struct StrBuf {
	char *p;
	size_t len, cap;
} StrBuf;

static void sb_addn(StrBuf *b, const char *s, size_t k)
{
	if (b->len + k + 2 > b->cap) { /* + 1 for the end, + 1 for a joined surrogate pair (3 bytes -> 4) */
		size_t cap = b->cap ? b->cap * 2 : 64;
		while (cap < b->len + k + 2)
			cap *= 2;
		char *p = as3_alloc_atomic(cap);
		if (b->len) {
			memcpy(p, b->p, b->len);
		}
		b->p = p, b->cap = cap;
	}
	char *q = b->p + b->len;
	if (k >= 3 && (unsigned char)s[0] == 0xED) {
		as3_surrogate_join(&q, b->p, &s, &k); /* as as3_cat_n joins the pieces */
	}
	memcpy(q, s, k);
	q += k;
	*q = 0;
	b->len = (size_t)(q - b->p);
}

static void sb_add(StrBuf *b, const char *s)
{
	if (s == NULL) {
		s = "null"; /* AS3: "a" + null is "anull" (as3_cat_n) */
	}
	sb_addn(b, s, strlen(s));
}

static const char *sb_done(const StrBuf *b)
{
	return b->p != NULL ? b->p : "";
}

/* characters start .. end (end not included). Slow on long texts: counts from the start. */
static const char *substr_bytes(const char *s, int32_t start, int32_t end)
{
	int32_t n = as3_strlen(s);
	if (start < 0) {
		start = 0;
	}
	if (end > n) {
		end = n;
	}
	if (end <= start) {
		return "";
	}
	/* both from the start of s: positions in a long string are then known at once (str_info) */
	bool h0, h1;
	int32_t b0 = byte_of_half(s, start, &h0), b1 = byte_of_half(s, end, &h1);
	if (!h0 && !h1) {
		char *p = as3_alloc_atomic((size_t)(b1 - b0) + 1);
		memcpy(p, s + b0, (size_t)(b1 - b0));
		return p;
	}
	/* a cut through a surrogate pair: the low half at the start, the high half at the end */
	char *p = as3_alloc_atomic((size_t)(b1 - b0) + 7), *q = p;
	if (h0) {
		uint32_t c = wide_code((const unsigned char *)s + b0) - 0x10000u;
		put_surrogate(q, 0xDC00u + (c & 0x3FF));
		q += 3;
		b0 += 4;
	}
	if (b1 > b0) {
		memcpy(q, s + b0, (size_t)(b1 - b0));
		q += b1 - b0;
	}
	if (h1) {
		uint32_t c = wide_code((const unsigned char *)s + b1) - 0x10000u;
		put_surrogate(q, 0xD800u + (c >> 10));
		q += 3;
	}
	*q = 0;
	return p;
}

const char *as3_str_charAt(const char *s, int32_t i)
{
	return (s && i >= 0 && i < as3_strlen(s)) ? substr_bytes(s, i, i + 1) : "";
}

Number as3_str_charCodeAt(const char *s, int32_t i)
{
	if (s == NULL || i < 0 || i >= as3_strlen(s)) {
		return NAN;
	}
	bool half;
	const unsigned char *p = (const unsigned char *)s + byte_of_half(s, i, &half);
	if (p[0] < 0x80) { return p[0]; }
	if (p[0] < 0xE0) { return ((p[0] & 0x1F) << 6) | (p[1] & 0x3F); }
	if (p[0] < 0xF0) { return ((p[0] & 0x0F) << 12) | ((p[1] & 0x3F) << 6) | (p[2] & 0x3F); }
	/* a surrogate pair: its high unit, or its low one */
	uint32_t c = wide_code(p) - 0x10000u;
	return half ? 0xDC00u + (c & 0x3FF) : 0xD800u + (c >> 10);
}

int32_t as3_str_indexOf(const char *s, const char *what, int32_t from)
{
	if (s == NULL || what == NULL) {
		return -1;
	}
	int32_t n = as3_strlen(s);
	if (from < 0) {
		from = 0;
	}
	if (from > n) {
		from = n; /* clamped, as Flash does (it returned -1: code scan KS-38) */
	}
	const char *p = strstr(s + byte_of(s, from), what);
	return p ? char_of(s, (int32_t)(p - s)) : -1;
}

int32_t as3_str_lastIndexOf(const char *s, const char *what, int32_t from)
{
	if (s == NULL || what == NULL) {
		return -1;
	}
	int32_t n = (int32_t)strlen(s), m = (int32_t)strlen(what);
	int32_t start = from >= as3_strlen(s) ? n : byte_of(s, from);
	for (int32_t i = (start < n - m ? start : n - m); i >= 0; i--)
		if (strncmp(s + i, what, (size_t)m) == 0) {
			return char_of(s, i);
		}
	return -1;
}

const char *as3_str_substr(const char *s, int32_t start, int32_t len)
{
	int32_t n = as3_strlen(s);
	if (start < 0) {
		start = n + start < 0 ? 0 : n + start;
	}
	if (len < 0) {
		len = 0;
	}
	return substr_bytes(s, start, (len > n - start) ? n : start + len);
}

const char *as3_str_substring(const char *s, int32_t start, int32_t end)
{
	int32_t n = as3_strlen(s);
	if (start < 0) { start = 0; }
	if (end < 0) { end = 0; }
	if (start > n) { start = n; }
	if (end > n) { end = n; }
	if (start > end) {
		int32_t t = start;
		start = end, end = t;
	}
	return substr_bytes(s, start, end);
}

const char *as3_str_slice(const char *s, int32_t start, int32_t end)
{
	int32_t n = as3_strlen(s);
	if (start < 0) { start = n + start < 0 ? 0 : n + start; }
	if (end < 0) { end = n + end < 0 ? 0 : n + end; }
	return substr_bytes(s, start, end);
}

const char *as3_str_toLowerCase(const char *s)
{
	char *p = as3_strdup(s ? s : "");
	for (char *q = p; *q; q++)
		*q = (char)tolower((unsigned char)*q);
	return p;
}

const char *as3_str_toUpperCase(const char *s)
{
	char *p = as3_strdup(s ? s : "");
	for (char *q = p; *q; q++)
		*q = (char)toupper((unsigned char)*q);
	return p;
}

void as3_box_bad_pointer(const void *p)
{
	fprintf(stderr, "as3: pointer %p does not fit in an Array item (47 bits, as3rt.h AnyBox)\n", p);
	abort();
}

const Any *List_anys(const As3List *l)
{
	uint32_t n = l ? l->length : 0;
	Any *out = as3_alloc((n ? n : 1) * sizeof *out); /* scanned: its values keep their objects alive */
	for (uint32_t i = 0; i < n; i++)
		out[i] = LIST_AT(l, i);
	return out;
}

const uint32_t *List_c_uints(const As3List *l)
{
	uint32_t n = l ? l->length : 0;
	uint32_t *out = as3_alloc_atomic((n ? n : 1) * sizeof *out);
	for (uint32_t i = 0; i < n; i++)
		out[i] = AS3_UINT(any_to_num(LIST_AT(l, i)));
	return out;
}

const Number *List_c_nums(const As3List *l)
{
	uint32_t n = l ? l->length : 0;
	Number *out = as3_alloc_atomic((n ? n : 1) * sizeof *out);
	for (uint32_t i = 0; i < n; i++)
		out[i] = any_to_num(LIST_AT(l, i));
	return out;
}

/* flash.geom.Point is {Number x, y} (flash/flash.h); this file does not include flash.h (it declares
   NativeBitmap_new itself), so the two numbers are copied as such */
const struct Point *List_c_points(const As3List *l)
{
	uint32_t n = l ? l->length : 0;
	Number *out = as3_alloc_atomic((n ? n : 1) * 2 * sizeof *out);
	for (uint32_t i = 0; i < n; i++) {
		const Number *p = any_to_obj(LIST_AT(l, i));
		out[2 * i] = p ? p[0] : 0;
		out[2 * i + 1] = p ? p[1] : 0;
	}
	return (const struct Point *)out;
}

const char *as3_str_replace(const char *s, Any pattern, Any with)
{
	/* a null pattern or replacement is the String "null" in Flash (it was read through NULL: audit
	   AUD-035, T_AuditArgs) */
	const char *pat = pattern.tag == ANY_T_NULL ? "null" : any_to_str(pattern);
	const char *w = with.tag == ANY_T_NULL ? "null" : any_to_str(with);
	if (s == NULL) {
		return NULL;
	}
	if (pat == NULL) {
		pat = "";
	}
	if (w == NULL) {
		w = "";
	}
	/* a RegExp literal arrives as "/text/flags": only plain text patterns are supported; "g" = all */
	bool all = false;
	if (pat[0] == '/' && strrchr(pat + 1, '/') != NULL) {
		const char *end = strrchr(pat + 1, '/');
		all = strchr(end, 'g') != NULL;
		pat = bytes_dup(pat + 1, (size_t)(end - pat - 1));
	}
	if (pat[0] == 0) { /* "abc".replace("", "-") is "-abc" (it was "abc": code scan KS-34) */
		if (!all) {
			return AS3_CAT(w, s);
		}
		StrBuf ev = {0};
		for (const char *q = s;;) {
			sb_add(&ev, w);
			if (*q == 0) {
				break;
			}
			const char *e = q + 1;
			while (((unsigned char)*e & 0xC0) == 0x80)
				e++;
			sb_addn(&ev, q, (size_t)(e - q));
			q = e;
		}
		return sb_done(&ev);
	}
	StrBuf out = {0};
	const char *p = s;
	for (;;) {
		const char *hit = strstr(p, pat);
		if (hit == NULL) {
			break;
		}
		sb_addn(&out, p, (size_t)(hit - p));
		sb_add(&out, w);
		p = hit + strlen(pat);
		if (!all) {
			break;
		}
	}
	sb_add(&out, p);
	return sb_done(&out);
}

As3List *as3_str_match(const char *s, Any pattern)
{
	const char *re = pattern.tag == ANY_T_NULL ? "null" : any_to_str(pattern);
	if (re == NULL) {
		re = "";
	}
	size_t n = strlen(re);
	char *body = NULL;
	const char *end = n >= 2 && re[0] == '/' ? strrchr(re, '/') : NULL;
	/* "/D(\d+)/g" -> "D(\d+)"; "/a" has no closing slash: it is the pattern itself (the length
	   was computed below zero and the copy ran off the heap: audit AUD-032, T_AuditArgs) */
	if (end != NULL && end != re) {
		size_t len = (size_t)(end - re) - 1;
		body = as3_alloc_atomic(len + 1);
		memcpy(body, re + 1, len);
		body[len] = 0;
		re = body;
	}
	As3Array *found = As3String_match(s, re);
	As3List *out = List_new();
	for (uint32_t k = 0; k < found->length; k++)
		List_push(out, any_str((const char *)found->items[k]));
	return out;
}

int32_t as3_str_search(const char *s, Any pattern)
{
	return as3_str_indexOf(s, any_to_str(pattern), 0);
}

/* ---- Any ---------------------------------------------------------------------------------- */

Number any_to_num_slow(Any a)
{
	switch (a.tag) {
	case ANY_T_NUM: return a.u.n;
	case ANY_T_BOOL: return a.u.b ? 1 : 0;
	case ANY_T_STR: return as3_str_num(a.u.s);
	case ANY_T_NULL: return 0;
	case ANY_T_UNDEF: return NAN;
	case ANY_T_OBJ: /* ToNumber(ToString(object)): the text of an XML node or of an Array is often a number (T_XmlIndex) */
		if (a.u.p == NULL) {
			return 0;
		}
		if (((const As3Object *)a.u.p)->klass == &As3Xml_class || as3_is_list_class(((const As3Object *)a.u.p)->klass)) {
			return as3_str_num(as3_obj_str(a.u.p));
		}
		return NAN;
	default: return NAN;
	}
}

bool any_to_bool_slow(Any a)
{
	switch (a.tag) {
	case ANY_T_NUM: return as3_truthy(a.u.n);
	case ANY_T_BOOL: return a.u.b;
	case ANY_T_STR: return a.u.s[0] != 0;
	case ANY_T_UNDEF:
	case ANY_T_NULL: return false;
	default: return true; /* every object */
	}
}

/* Number(p) of a value struct (Point, Rectangle, Matrix, ColorTransform): NaN; of a null one 0 (KS-03) */
Number as3_struct_num(const void *p)
{
	return p != NULL ? NAN : 0;
}

const char *any_to_str_slow(Any a)
{
	switch (a.tag) {
	case ANY_T_NUM: return as3_num_str(a.u.n);
	case ANY_T_BOOL: return as3_bool_str(a.u.b);
	case ANY_T_STR: return a.u.s;
	case ANY_T_OBJ: return as3_obj_str(a.u.p);
	case ANY_T_CLASS: return AS3_CAT("[class ", ((const As3Class *)a.u.p)->name, "]");
	case ANY_T_POINT: return AS3_CAT("(x=", as3_num_str(((Number *)a.u.p)[0]), ", y=", as3_num_str(((Number *)a.u.p)[1]), ")");
	case ANY_T_RECT: { /* {x, y, width, height}: Flash's Rectangle.toString (code scan KS-03) */
		const Number *r = a.u.p;
		return AS3_CAT("(x=", as3_num_str(r[0]), ", y=", as3_num_str(r[1]), ", w=", as3_num_str(r[2]), ", h=", as3_num_str(r[3]), ")");
	}
	case ANY_T_RAW: return "[object]";
	case ANY_T_NULL: return NULL; /* String(null) is "null", but a null String variable stays null */
	default: return "undefined";
	}
}

static bool is_xml(Any v)
{
	return v.tag == ANY_T_OBJ && v.u.p != NULL && ((const As3Object *)v.u.p)->klass == &As3Xml_class;
}

/* an XMLList: here a list whose first item is an XML (an empty list stays an Array) */
static bool is_xml_list(Any v)
{
	if (v.tag != ANY_T_OBJ || v.u.p == NULL || !as3_is_list_class(((const As3Object *)v.u.p)->klass)) {
		return false;
	}
	const As3List *l = v.u.p;
	return l->length > 0 && is_xml(LIST_AT(l, 0));
}

/* E4X equality (ECMA-357 11.5.1) when a side is XML or an XMLList: 1 / 0, or -1 when neither is.
   An XMLList: each item against the other list's, or its one item against the other value. Two XML with
   simple content (text only): their text; else their markup (ADAPTATION: E4X compares the trees, the
   order of attributes does not count; here the markup text does). XML and any other value: ToString of
   both. The number path compared numbers and true / false as numbers: <hasWeaponOne>true</hasWeaponOne>
   == true was false, and Snailiad read every flag of its save as false (a picked-up weapon was gone after
   a restart, 2026-12-02, T_XmlEqualsBool) */
static int e4x_eq(Any a, Any b)
{
	bool la = is_xml_list(a), lb = is_xml_list(b);
	if (la || lb) {
		const As3List *l = la ? a.u.p : b.u.p;
		Any other = la ? b : a;
		if (la && lb) {
			const As3List *m = b.u.p;
			if (l->length != m->length) {
				return 0;
			}
			for (uint32_t i = 0; i < l->length; i++)
				if (!any_eq(LIST_AT(l, i), LIST_AT(m, i))) {
					return 0;
				}
			return 1;
		}
		return l->length == 1 ? any_eq(LIST_AT(l, 0), other) : 0;
	}
	bool xa = is_xml(a), xb = is_xml(b);
	if (!xa && !xb) {
		return -1;
	}
	if (xa && xb) {
		const As3Xml *x = a.u.p, *y = b.u.p;
		if (x == y) {
			return 1;
		}
		bool sx = x->childList->length == 0, sy = y->childList->length == 0;
		if (sx && sy) {
			return strcmp(x->text ? x->text : "", y->text ? y->text : "") == 0;
		}
		return strcmp(Xml_toXMLString(x), Xml_toXMLString(y)) == 0;
	}
	Any other = xa ? b : a;
	const char *sx = Xml_toString(xa ? a.u.p : b.u.p), *so = any_to_str(other);
	return sx != NULL && so != NULL && strcmp(sx, so) == 0;
}

bool any_eq(Any a, Any b)
{
	if (a.tag <= ANY_T_NULL || b.tag <= ANY_T_NULL) {
		return a.tag <= ANY_T_NULL && b.tag <= ANY_T_NULL;
	}
	if (a.tag == ANY_T_STR && b.tag == ANY_T_STR) {
		return strcmp(a.u.s, b.u.s) == 0;
	}
	if (a.tag >= ANY_T_OBJ || b.tag >= ANY_T_OBJ) {
		int x = e4x_eq(a, b);
		if (x >= 0) {
			return x == 1;
		}
		/* an Array and a number or Boolean: AS3's ToPrimitive, its text read as a number ([5] == 5, [] == 0) */
		{
			Any o = a.tag >= ANY_T_OBJ ? a : b, v = a.tag >= ANY_T_OBJ ? b : a;
			if ((v.tag == ANY_T_NUM || v.tag == ANY_T_BOOL) && o.tag == ANY_T_OBJ && o.u.p != NULL &&
				as3_is_list_class(((As3Object *)o.u.p)->klass)) {
				const char *so = any_to_str(o);
				return so != NULL && as3_str_num(so) == any_to_num(v);
			}
		}
		/* an XML attribute list compares as its text; everything else by identity */
		if (a.tag == ANY_T_STR || b.tag == ANY_T_STR) {
			const char *sa = any_to_str(a), *sb = any_to_str(b);
			return sa && sb && strcmp(sa, sb) == 0;
		}
		if (a.tag == ANY_T_OBJ && b.tag == ANY_T_OBJ && a.u.p != b.u.p && ((As3Object *)a.u.p)->klass == &As3Closure_class &&
			((As3Object *)b.u.p)->klass == &As3Closure_class) {
			const As3Closure *x = a.u.p, *y = b.u.p;
			return x->self == y->self && x->fn == y->fn;
		}
		return a.tag >= ANY_T_OBJ && b.tag >= ANY_T_OBJ && a.u.p == b.u.p;
	}
	return any_to_num(a) == any_to_num(b); /* Number, Boolean and numeric Strings */
}

/* AS3 ===: no conversion. Different types are never equal (null !== undefined, "1" !== 1); numbers
   by value (NaN !== NaN), strings by text, objects by identity (a bound method by object + function). */
bool any_strict_eq(Any a, Any b)
{
	if (a.tag >= ANY_T_OBJ && b.tag >= ANY_T_OBJ) {
		if (a.u.p != b.u.p && a.tag == ANY_T_OBJ && b.tag == ANY_T_OBJ && ((As3Object *)a.u.p)->klass == &As3Closure_class &&
			((As3Object *)b.u.p)->klass == &As3Closure_class) {
			const As3Closure *x = a.u.p, *y = b.u.p;
			return x->self == y->self && x->fn == y->fn;
		}
		return a.u.p == b.u.p;
	}
	if (a.tag != b.tag) {
		return false;
	}
	switch (a.tag) {
	case ANY_T_BOOL: return a.u.b == b.u.b;
	case ANY_T_NUM: return a.u.n == b.u.n;
	case ANY_T_STR: return strcmp(a.u.s, b.u.s) == 0;
	default: return true; /* undefined, null */
	}
}

const char *any_String(Any a)
{
	if (a.tag == ANY_T_UNDEF) {
		return "undefined";
	}
	const char *s = any_to_str(a);
	return s ? s : "null";
}

Any any_add(Any a, Any b)
{
	if (a.tag == ANY_T_STR || b.tag == ANY_T_STR || a.tag == ANY_T_OBJ || b.tag == ANY_T_OBJ) {
		const char *sa = any_to_str(a), *sb = any_to_str(b);
		return any_str(AS3_CAT(sa ? sa : "null", sb ? sb : "null"));
	}
	return any_num(any_to_num(a) + any_to_num(b));
}

/* s + b with s a String and b untyped (as2c emit.py cat_parts): a text when s is one; a null s is no string,
   so the add is AVM2's on (null, b): a number addition unless b is a string or an object. Flixel 1.x's
   arrayToCSV (`var csv:String = null; csv += Data[0]`) made "null26" of Robot Wants Kitty's first tile,
   which parsed as 0: the title's top-left tile was missing (2026-11-27, T_StrNullAny) */
const char *as3_str_add_any(const char *s, Any b)
{
	if (s != NULL) {
		return AS3_CAT(s, any_to_str(b));
	}
	return any_to_str(any_add(ANY_NULL, b));
}

/* a + s, the same the other way round */
const char *as3_any_add_str(Any a, const char *s)
{
	if (s != NULL) {
		return AS3_CAT(any_to_str(a), s);
	}
	return any_to_str(any_add(a, ANY_NULL));
}

const char *any_typeof(Any a)
{
	switch (a.tag) {
	case ANY_T_NUM: return "number";
	case ANY_T_BOOL: return "boolean";
	case ANY_T_STR: return "string";
	case ANY_T_UNDEF: return "undefined";
	case ANY_T_OBJ:
		if (((As3Object *)a.u.p)->klass == &As3Closure_class) { return "function"; }
		if (((As3Object *)a.u.p)->klass == &As3Xml_class) { return "xml"; }
		return "object";
	default: return "object";
	}
}

const char *any_superclassName(Any a)
{
	const As3Class *k = a.tag == ANY_T_CLASS ? a.u.p : a.tag == ANY_T_OBJ ? ((As3Object *)a.u.p)->klass : NULL;
	if (k == NULL) {
		return a.tag <= ANY_T_NULL ? NULL : "Object";
	}
	if (k == &As3Dict_class) {
		return NULL;
	}
	return k->super != NULL ? k->super->name : "Object";
}

const char *any_className(Any a)
{
	switch (a.tag) {
	case ANY_T_NUM: return a.u.n == floor(a.u.n) ? "int" : "Number";
	case ANY_T_BOOL: return "Boolean";
	case ANY_T_STR: return "String";
	case ANY_T_OBJ: return ((As3Object *)a.u.p)->klass ? ((As3Object *)a.u.p)->klass->name : "Object";
	case ANY_T_CLASS: return ((const As3Class *)a.u.p)->name;
	case ANY_T_POINT: return "Point";
	case ANY_T_RECT: return "Rectangle";
	case ANY_T_RAW: return "Object";
	default: return "null";
	}
}

/* ---- Array ---------------------------------------------------------------------------------- */

/* room for n items; exact: a new list of a known size gets just that (a literal [x] took room for 4:
   Snailiad's mini map makes 137 000 of one item, 3 MB on the 3DS, 2026-11-22). A list that grows by
   push starts at 4 and doubles. */
/* A new list of at most LIST_INSIDE_MAX items, its size known (a literal [x], new Array(3)), is ONE block:
   the items right after the list (list_new_with). Snailiad's mini map has 137 000 one-item lists
   ([i], the frames of an animation): their items were 137 000 more blocks for every collection to mark
   (a 433 ms pause every 3 s on the 3DS, 2026-11-22). The block is scanned word by word as an object is;
   the collector reads a boxed pointer there too (as3gc.c scan). When it grows, the items move to a block
   of their own as for any list. */
#define LIST_INSIDE_MAX 4u
#define LIST_INSIDE_AT ((sizeof(As3List) + 7u) & ~(size_t)7u) /* an AnyBox is 8 bytes: 8-aligned */
static bool list_items_inside(const As3List *l)
{
	return (const char *)l->items == (const char *)l + LIST_INSIDE_AT;
}

static As3List *list_new_with(uint32_t n)
{
	if (n == 0 || n > LIST_INSIDE_MAX) {
		return List_new();
	}
	As3List *l = LIST_ALLOC(LIST_INSIDE_AT + n * sizeof(AnyBox));
	l->klass = &As3List_class;
	l->items = (AnyBox *)((char *)l + LIST_INSIDE_AT);
	l->capacity = n;
	return l;
}

static void list_reserve_to(As3List *l, uint32_t n, bool exact)
{
	if (n <= l->capacity) {
		return;
	}
	uint32_t cap = l->capacity ? l->capacity : (exact ? n : 4);
	while (cap < n)
		cap = cap > UINT32_MAX / 2 ? n : cap * 2; /* no wrap to 0 (an endless loop: code scan KS-04) */
	/* a list owns its items alone, and every function here reads l->items again after this: a large
	   block grows in place (as3_gc_grow), without the holes that made Snailiad's map not fit (3DS) */
	size_t each = l->compact ? sizeof(int16_t) : sizeof(AnyBox); /* As3List.compact: short items */
	void *items;
	if (l->items != NULL && !list_items_inside(l) && cap * each >= 64u * 1024u) {
		items = as3_gc_grow(l->items, cap * each);
	} else {
		items = l->compact ? SHORTS_ALLOC(cap * each) : ITEMS_ALLOC(cap * each);
		if (l->length) {
			memcpy(items, l->items, l->length * each);
		}
	}
	l->items = items;
	l->capacity = cap;
}

/* as3rt.h As3List.compact: the short whole numbers become AnyBox items (the list keeps its capacity) */
void list_widen(As3List *l)
{
	if (!l->compact) {
		return;
	}
	uint32_t cap = l->capacity ? l->capacity : 1;
	AnyBox *items = ITEMS_ALLOC(cap * sizeof *items); /* zeroed: undefined */
	const int16_t *s = (const int16_t *)(const void *)l->items;
	for (uint32_t i = 0; i < l->length; i++)
		if (s[i] != LIST_SHORT_UNDEF) {
			items[i] = any_box(any_num((Number)s[i]));
		}
	l->items = items;
	l->capacity = cap;
	l->compact = 0;
}

static void list_reserve(As3List *l, uint32_t n)
{
	list_reserve_to(l, n, false);
}

/* ---- Vector: bounds and fixed length (As3List.vector) ---- */
static void vector_index_error(int32_t i, uint32_t length)
{
	char m[96];
	snprintf(m, sizeof m, "Error #1125: The index %ld is out of range %lu.", (long)i, (unsigned long)length);
	as3_throw(as3_make_error("RangeError", as3_strdup(m), 1125));
}

static void vector_fixed_error(const As3List *l)
{
	if (l != NULL && l->vector == 2) {
		as3_throw(as3_make_error("RangeError", "Error #1126: Cannot change the length of a fixed Vector.", 1126));
	}
}

Any List_getMiss(const As3List *l, int32_t i)
{
	if (l != NULL && l->vector) {
		vector_index_error(i, l->length);
	}
	return ANY_UNDEF;
}

As3List *Vector_make(As3List *l, bool fixed)
{
	l->vector = fixed ? 2 : 1;
	return l;
}

bool Vector_get_fixed(const As3List *l)
{
	return l != NULL && l->vector == 2;
}

void Vector_set_fixed(As3List *l, bool fixed)
{
	if (l != NULL) {
		l->vector = fixed ? 2 : 1;
	}
}

/* the items from `from` up to `to` are past the list's end now: emptied, as the collector scans the
   whole block (AS3_GC_ANYS), and what they pointed to stayed alive in a list that looked empty (pop,
   shift, splice, length = 0; audit LSCAN-07, 2026-11-25). Short whole numbers hold no pointers. */
static void list_clear_tail(As3List *l, uint32_t from, uint32_t to)
{
	if (l == NULL || l->compact || l->items == NULL) {
		return;
	}
	if (to > l->capacity) {
		to = l->capacity;
	}
	for (uint32_t i = from; i < to; i++)
		list_put_hole(l, i);
}

static void list_sync(As3List *l);

uint32_t List_setLength(As3List *l, uint32_t n, Any fill)
{
	if (n != l->length) {
		vector_fixed_error(l);
	}
	if (n > LIST_LENGTH_MAX) {
		/* ADAPTATION: Flash Player keeps a sparse Array of any uint length; ours are dense, so a length
		   past the largest list is RangeError #1005, as new Array(-1). It was an endless loop: the capacity
		   doubled until the uint wrapped to 0 (code scan KS-04, T_ScanLength) */
		char m[96];
		snprintf(m, sizeof m, "Error #1005: Array index is not a positive integer (%u).", (unsigned)n);
		as3_throw(as3_make_error("RangeError", as3_strdup(m), 1005));
	}
	if (n > l->length) {
		list_reserve(l, n);
		for (uint32_t i = l->length; i < n; i++) {
			if (fill.tag == ANY_T_UNDEF) {
				list_put_hole(l, i); /* `a.length = 10`: holes, not items set to undefined */
			} else {
				LIST_PUT(l, i, fill);
			}
		}
	} else {
		list_clear_tail(l, n, l->length);
	}
	l->length = n;
	list_sync(l); /* a view of an engine array: `group.members.length = 0` empties the group (code scan KS-37) */
	return n;
}

As3List *List_new(void)
{
	As3List *l = LIST_ALLOC(sizeof *l);
	l->klass = &As3List_class;
	return l;
}

As3List *List_sized(int32_t length)
{
	As3List *l = list_new_with(length > 0 ? (uint32_t)length : 0);
	if (length > 0) {
		list_reserve_to(l, (uint32_t)length, true);
		l->length = (uint32_t)length; /* as3_alloc zeroes: every item is undefined */
	}
	return l;
}

As3List *List_filled(int32_t length, Any value)
{
	As3List *l = List_sized(length);
	for (uint32_t i = 0; i < l->length; i++)
		LIST_PUT(l, i, value);
	return l;
}

/* new Array(n): n must be a whole number 0 .. 2^32 - 1, else RangeError #1005 (-1 gave an empty
   Array and 1.5 one item: audit LSCAN-12, 2026-11-25) */
As3List *List_newLength(Number n)
{
	if (!(n >= 0 && n <= 4294967295.0 && n == floor(n))) {
		char m[96];
		snprintf(m, sizeof m, "Error #1005: Array index is not a positive integer (%s).", any_to_str(any_num(n)));
		as3_throw(as3_make_error("RangeError", as3_strdup(m), 1005));
	}
	return List_sized(n > 0x7fffffff ? 0x7fffffff : (int32_t)n);
}

As3List *List_new1(Any arg)
{
	if (arg.tag == ANY_T_NUM) {
		return List_newLength(arg.u.n);
	}
	return List_of(1, &arg);
}

As3List *List_ofNums(const Number *items, uint32_t count)
{
	As3List *l = List_sized((int32_t)count);
	for (uint32_t i = 0; i < count; i++)
		LIST_PUT(l, i, any_num(items[i]));
	return l;
}

As3List *List_ofStrs(const char *const *items, uint32_t count)
{
	As3List *l = List_sized((int32_t)count);
	for (uint32_t i = 0; i < count; i++)
		LIST_PUT(l, i, any_str(items[i]));
	return l;
}

As3List *List_of(uint32_t count, const Any *items)
{
	As3List *l = list_new_with(count);
	list_reserve_to(l, count, true);
	for (uint32_t i = 0; i < count; i++)
		LIST_PUT(l, i, items[i]);
	l->length = count;
	return l;
}

/* a list made by List_fromArray: copy its items back into the engine array */
static void list_sync(As3List *l)
{
	if (l == NULL || l->source == NULL) {
		return;
	}
	As3Array *a = (As3Array *)l->source;
	As3Array_set_length(a, l->length);
	for (uint32_t i = 0; i < l->length; i++)
		a->items[i] = as3_wb_ptr(any_to_obj(LIST_AT(l, i)));
}

Any List_set(As3List *l, int32_t i, Any v)
{
	/* a Vector grows only at its end, a fixed one not at all: index errors (#1125) */
	if (l != NULL && l->vector && (i < 0 || (uint32_t)i > l->length || (l->vector == 2 && (uint32_t)i == l->length))) {
		vector_index_error(i, l->length);
	}
	if (l == NULL || i < 0) {
		return v;
	}
	int16_t s;
	/* an empty list without items, given a short whole number: short items (as3rt.h As3List.compact) */
	if (l->items == NULL && l->length == 0 && !l->vector && l->source == NULL && v.tag == ANY_T_NUM && list_short_of(v, &s)) {
		l->compact = 1;
	}
	if ((uint32_t)i >= l->length) {
		list_reserve(l, (uint32_t)i + 1);
		if (l->compact) {
			for (uint32_t k = l->length; k < (uint32_t)i; k++)
				((int16_t *)(void *)l->items)[k] = LIST_SHORT_UNDEF;
		} else {
			memset(l->items + l->length, 0, ((uint32_t)i + 1 - l->length) * sizeof *l->items);
		}
		l->length = (uint32_t)i + 1;
	}
	LIST_PUT(l, i, v);
	list_sync(l);
	return v;
}

/* as3rt.h ANYBOX_T_RECT_IN */
#define RECT_IN_FITS(v, bits) ((v) >= 0 && (v) < (Number)(1u << (bits)) && (v) == (Number)(int32_t)(v))
void List_setNewRect(As3List *l, int32_t i, Number x, Number y, Number w, Number h)
{
	if (l != NULL && !l->vector && l->source == NULL && i >= 0 && RECT_IN_FITS(x, 13) && RECT_IN_FITS(y, 14) &&
		RECT_IN_FITS(w, 10) && RECT_IN_FITS(h, 10)) {
		list_widen(l);
		if ((uint32_t)i >= l->length) {
			list_reserve(l, (uint32_t)i + 1);
			memset(l->items + l->length, 0, ((uint32_t)i + 1 - l->length) * sizeof *l->items);
			l->length = (uint32_t)i + 1;
		}
		l->items[i].v = ((uint64_t)ANYBOX_T_RECT_IN << 47) | ((uint64_t)(uint32_t)x << 34) | ((uint64_t)(uint32_t)y << 20) |
			((uint64_t)(uint32_t)w << 10) | (uint64_t)(uint32_t)h;
		return;
	}
	Number *r = as3_alloc_atomic(4 * sizeof(Number)); /* a Rectangle: {x, y, width, height} (as3rt.h ANY_T_RECT) */
	r[0] = x, r[1] = y, r[2] = w, r[3] = h;
	List_set(l, i, any_rect(r));
}

void List_pushNewRect(As3List *l, Number x, Number y, Number w, Number h)
{
	if (l != NULL && !l->vector && l->source == NULL) {
		List_setNewRect(l, (int32_t)l->length, x, y, w, h);
		return;
	}
	Number *r = as3_alloc_atomic(4 * sizeof(Number));
	r[0] = x, r[1] = y, r[2] = w, r[3] = h;
	List_push(l, any_rect(r));
}

Any list_item_rect(const As3List *cl, uint32_t i)
{
	As3List *l = (As3List *)cl; /* making the object changes nothing the program can see */
	uint64_t v = l->items[i].v;
	Number *r = as3_alloc_atomic(4 * sizeof(Number));
	r[0] = (Number)((v >> 34) & 8191u), r[1] = (Number)((v >> 20) & 16383u);
	r[2] = (Number)((v >> 10) & 1023u), r[3] = (Number)(v & 1023u);
	Any a = any_rect(r);
	LIST_PUT(l, i, a);
	return a;
}

uint32_t List_push_slow(As3List *l, Any v)
{
	/* an Array with room: the item and the length (List_set's checks, growth and sync are not needed;
	   a tile map pushes a million items: Snailiad, 2026-11-26) */
	if (l != NULL && !l->vector && l->source == NULL && l->items != NULL && l->length < l->capacity) {
		LIST_PUT(l, l->length, v);
		return ++l->length;
	}
	vector_fixed_error(l); /* push on a fixed Vector: #1126 */
	List_set(l, (int32_t)l->length, v);
	return l->length;
}

/* push(a, b, c) / unshift(a, b, c): one call, the items already evaluated left to right (as2c; code scan
   KS-05: each push was a statement before the expression, also when a condition skipped it) */
uint32_t List_pushAll(As3List *l, uint32_t n, const Any *items)
{
	for (uint32_t i = 0; i < n; i++)
		List_push(l, items[i]);
	return l->length;
}

uint32_t List_unshiftAll(As3List *l, uint32_t n, const Any *items)
{
	for (uint32_t i = n; i > 0; i--)
		List_unshift(l, items[i - 1]);
	return l->length;
}

uint32_t List_unshift(As3List *l, Any v)
{
	vector_fixed_error(l);
	list_widen(l); /* items moved: AnyBox items (as3rt.h As3List.compact) */
	list_reserve(l, l->length + 1);
	memmove(l->items + 1, l->items, l->length * sizeof *l->items);
	as3_gc_remember_block(l->items); /* values moved without the barrier (as3gc.c CARDS) */
	LIST_PUT(l, 0, v);
	++l->length;
	list_sync(l);
	return l->length;
}

Any List_pop(As3List *l)
{
	vector_fixed_error(l);
	if (l == NULL || l->length == 0) {
		return ANY_UNDEF;
	}
	Any v = LIST_AT(l, --l->length);
	list_clear_tail(l, l->length, l->length + 1);
	list_sync(l);
	return v;
}

Any List_shift(As3List *l)
{
	vector_fixed_error(l);
	if (l == NULL || l->length == 0) {
		return ANY_UNDEF;
	}
	Any v = LIST_AT(l, 0);
	list_widen(l);
	memmove(l->items, l->items + 1, (l->length - 1) * sizeof *l->items);
	as3_gc_remember_block(l->items); /* values moved without the barrier (as3gc.c CARDS) */
	l->length--;
	list_clear_tail(l, l->length, l->length + 1);
	list_sync(l);
	return v;
}

static bool strict_eq(Any a, Any b)
{
	if (a.tag != b.tag) {
		return false;
	}
	switch (a.tag) {
	case ANY_T_NUM: return a.u.n == b.u.n;
	case ANY_T_BOOL: return a.u.b == b.u.b;
	case ANY_T_STR: return strcmp(a.u.s, b.u.s) == 0;
	case ANY_T_UNDEF:
	case ANY_T_NULL: return true;
	default: return a.u.p == b.u.p;
	}
}

/* indexOf of an object (any pointer tag: strict_eq compares the pointers): its boxed bits compared, no item
   unboxed. A rectangle kept in its item (ANYBOX_T_RECT_IN) is no object yet, so it is never this one.
   FlxGroup.add's `members.indexOf(object)` for every member added: a quarter of Snailiad's world setup in
   Azahar (the mini map adds 1 144 sprites to one group, 2026-11-26). -2: not an object, search as before */
static int32_t list_find_object(const As3List *l, Any v, uint32_t from)
{
	if (v.tag < ANY_T_OBJ || v.u.p == NULL) {
		return -2;
	}
	if (l == NULL || l->compact) {
		return -1; /* short whole numbers only */
	}
	uint64_t want = any_box(v).v;
	for (uint32_t i = from; i < l->length; i++)
		if (l->items[i].v == want) {
			return (int32_t)i;
		}
	return -1;
}

int32_t List_indexOf(const As3List *l, Any v)
{
	int32_t found = list_find_object(l, v, 0);
	if (found != -2) {
		return found;
	}
	for (uint32_t i = 0; l != NULL && i < l->length; i++)
		if (strict_eq(LIST_AT(l, i), v)) {
			return (int32_t)i;
		}
	return -1;
}

int32_t List_lastIndexOf(const As3List *l, Any v)
{
	for (int32_t i = l ? (int32_t)l->length - 1 : -1; i >= 0; i--)
		if (strict_eq(LIST_AT(l, i), v)) {
			return i;
		}
	return -1;
}

/* Array.indexOf(v, fromIndex) / lastIndexOf(v, fromIndex): the start index was dropped (audit AUD-031,
   T_AuditArgs) */
int32_t List_indexOfFrom(const As3List *l, Any v, Number from)
{
	Number n = l ? l->length : 0;
	if (from != from) {
		from = 0;
	}
	if (from < 0) {
		from = n + from < 0 ? 0 : n + from;
	}
	if (from >= n) {
		return -1;
	}
	int32_t found = list_find_object(l, v, (uint32_t)(int64_t)from);
	if (found != -2) {
		return found;
	}
	for (Number i = (Number)(int64_t)from; i < n; i++)
		if (strict_eq(LIST_AT(l, (uint32_t)i), v)) {
			return (int32_t)i;
		}
	return -1;
}

int32_t List_lastIndexOfFrom(const As3List *l, Any v, Number from)
{
	Number n = l ? l->length : 0;
	if (from != from) {
		from = n - 1;
	}
	if (from < 0) {
		from = n + from;
	}
	if (from > n - 1) {
		from = n - 1;
	}
	for (Number i = (Number)(int64_t)from; i >= 0; i--)
		if (strict_eq(LIST_AT(l, (uint32_t)i), v)) {
			return (int32_t)i;
		}
	return -1;
}

const char *List_join(const As3List *l, const char *sep)
{
	if (l == NULL || l->length == 0) {
		return "";
	}
	if (sep == NULL) { /* join(null): "null" between the items, as Flash (audit AUD-035) */
		sep = "null";
	}
	size_t total = 1, seplen = strlen(sep);
	const char **parts = as3_alloc(l->length * sizeof *parts);
	for (uint32_t i = 0; i < l->length; i++) {
		const char *s = LIST_AT(l, i).tag <= ANY_T_NULL ? "" : any_to_str(LIST_AT(l, i));
		parts[i] = s ? s : "";
		total += strlen(parts[i]) + seplen;
	}
	char *out = as3_alloc_atomic(total), *q = out;
	for (uint32_t i = 0; i < l->length; i++) {
		if (i) {
			memcpy(q, sep, seplen);
			q += seplen;
		}
		size_t k = strlen(parts[i]);
		memcpy(q, parts[i], k);
		q += k;
	}
	return out;
}

const char *List_toString(const As3List *l)
{
	return List_join(l, ",");
}

As3List *List_slice(const As3List *l, int32_t start, int32_t end)
{
	As3List *out = List_new();
	int32_t n = l ? (int32_t)l->length : 0;
	if (start < 0) { start = n + start < 0 ? 0 : n + start; }
	if (end < 0) { end = n + end < 0 ? 0 : n + end; }
	if (end > n) { end = n; }
	for (int32_t i = start; i < end; i++)
		List_push(out, LIST_AT(l, i));
	return out;
}

As3List *List_splice(As3List *l, int32_t start, int32_t deleteCount, const As3List *insert)
{
	return List_spliceTo(l, start, deleteCount, insert, true);
}

/* l.splice(...) as a statement: the same change, no Array of the removed items (as2c, audit 2026-11-26:
   EventDispatcher and SoundChannel made ~5 000 for nothing in Snailiad's play) */
void List_spliceDrop(As3List *l, int32_t start, int32_t deleteCount, const As3List *insert)
{
	List_spliceTo(l, start, deleteCount, insert, false);
}

As3List *List_spliceTo(As3List *l, int32_t start, int32_t deleteCount, const As3List *insert, bool keep)
{
	As3List *removed = keep ? List_new() : NULL;
	int32_t n = (int32_t)l->length;
	if (l->vector == 2 && (deleteCount != 0 || (insert != NULL && insert->length != 0))) {
		vector_fixed_error(l); /* (a splice that keeps the length is allowed by Flash; rare: refused too) */
	}
	if (start < 0) { start = n + start < 0 ? 0 : n + start; }
	if (start > n) { start = n; }
	if (deleteCount < 0) { deleteCount = 0; }
	if (deleteCount > n - start) { deleteCount = n - start; }
	for (int32_t i = 0; keep && i < deleteCount; i++)
		List_push(removed, LIST_AT(l, start + i));
	int32_t ins = insert ? (int32_t)insert->length : 0;
	list_widen(l);
	list_reserve(l, (uint32_t)(n - deleteCount + ins));
	memmove(l->items + start + ins, l->items + start + deleteCount, (size_t)(n - start - deleteCount) * sizeof *l->items);
	as3_gc_remember_block(l->items); /* values moved without the barrier (as3gc.c CARDS) */
	for (int32_t i = 0; i < ins; i++)
		LIST_PUT(l, start + i, LIST_AT(insert, i));
	l->length = (uint32_t)(n - deleteCount + ins);
	list_clear_tail(l, l->length, (uint32_t)n);
	list_sync(l);
	return removed;
}

As3List *List_concat(const As3List *l, Any more)
{
	As3List *out = List_slice(l, 0, 0x7fffffff);
	if (more.tag == ANY_T_OBJ && as3_is_list_class(((As3Object *)more.u.p)->klass)) {
		const As3List *m = more.u.p;
		for (uint32_t i = 0; i < m->length; i++)
			List_push(out, LIST_AT(m, i));
	} else {
		List_push(out, more); /* undefined too: [1, 2].concat(undefined) has 3 items (code scan KS-33) */
	}
	return out;
}

As3List *List_reverse(As3List *l)
{
	for (uint32_t i = 0, j = l->length; i + 1 < j; i++) {
		Any t = LIST_AT(l, i);
		LIST_PUT(l, i, LIST_AT(l, --j));
		LIST_PUT(l, j, t);
	}
	list_sync(l);
	return l;
}

/* The settings of the sort that runs now. A compare function may sort another Array (a nested sort):
   sort_run keeps the outer sort's settings and puts them back (2026-11-22: the inner sort's settings
   stayed, the outer one went on with them and sorted wrongly). Options: 1 CASEINSENSITIVE,
   2 DESCENDING, 4 UNIQUESORT, 8 RETURNINDEXEDARRAY, 16 NUMERIC. */
static const char *sortField;
static uint32_t sortOptions;
static Any sortFn;
static bool sortEqualSeen; /* UNIQUESORT: two items compared equal */
/* sortOn(["z", "t"], [NUMERIC, NUMERIC]): the fields in turn, each with its options (one number: all);
   only the first field was used (audit LSCAN-13, 2026-11-25) */
static const As3List *sortFields, *sortFieldOptions;
static const As3List *sortSource; /* RETURNINDEXEDARRAY: the items are indices into this list */

/* two values by the options (no compare function): -1, 0, 1, DESCENDING applied */
static int sort_cmp_values(Any a, Any b, uint32_t options)
{
	int r;
	if (options & 16) {
		Number x = any_to_num(a), y = any_to_num(b);
		r = x < y ? -1 : x > y ? 1 : 0;
	} else {
		const char *x = any_to_str(a), *y = any_to_str(b);
		x = x ? x : "null", y = y ? y : "null";
		if (options & 1) { /* CASEINSENSITIVE (ASCII letters) */
			while (*x && tolower((unsigned char)*x) == tolower((unsigned char)*y))
				x++, y++;
			r = tolower((unsigned char)*x) - tolower((unsigned char)*y);
		} else {
			r = strcmp(x, y);
		}
		r = r < 0 ? -1 : r > 0 ? 1 : 0;
	}
	return (options & 2) ? -r : r;
}

static int sort_cmp(Any a, Any b)
{
	int r;
	/* the compare function (or a getter) may sort another Array, and leave that sort by an exception it
	   catches itself: the settings of THIS sort are put back after it (audit LSCAN-14, 2026-11-25) */
	const char *field = sortField;
	uint32_t options = sortOptions;
	Any fn = sortFn;
	const As3List *fields = sortFields, *fieldOptions = sortFieldOptions, *source = sortSource;
	if (fn.tag == ANY_T_OBJ) {
		Any args[2] = {a, b};
		/* the sign of what it returns: 0.5 is "greater" (a cast to int made it 0: equal) */
		Number d = any_to_num(any_callv(fn, 2, args));
		r = d > 0 ? 1 : d < 0 ? -1 : 0;
		r = (options & 2) ? -r : r;
	} else if (fields != NULL) {
		r = 0;
		for (uint32_t k = 0; k < fields->length && r == 0; k++) {
			const char *f = any_to_str(LIST_AT(fields, k));
			uint32_t o = fieldOptions != NULL && k < fieldOptions->length ? (uint32_t)any_to_num(LIST_AT(fieldOptions, k)) : options;
			r = sort_cmp_values(dyn_get(a, f ? f : "null"), dyn_get(b, f ? f : "null"), o);
		}
	} else {
		if (field != NULL) {
			a = dyn_get(a, field), b = dyn_get(b, field);
		}
		r = sort_cmp_values(a, b, options);
	}
	sortField = field, sortOptions = options, sortFn = fn;
	sortFields = fields, sortFieldOptions = fieldOptions, sortSource = source;
	if (r == 0) {
		sortEqualSeen = true;
	}
	return r;
}

/* Array.sort / sortOn as Flash does it: undefined items go to the end WITHOUT being given to the
   compare function (Flixel's FlxGroup.sort on a members Array grown with `length =`), the others are
   sorted stably (merge sort: FlxGroup.sort runs every frame in Anodyne, an insertion sort was O(n^2)).
   The work is done in copies: when the compare function throws, the Array is left as it was. */
static int sort_cmp_item(Any a, Any b);
static void merge_sort(AnyBox *a, AnyBox *tmp, uint32_t n)
{
	if (n < 2) {
		return;
	}
	if (n <= 8) { /* short runs: insertion */
		for (uint32_t i = 1; i < n; i++) {
			AnyBox v = a[i];
			uint32_t j = i;
			while (j > 0 && sort_cmp_item(any_unbox(a[j - 1]), any_unbox(v)) > 0) {
				a[j] = a[j - 1];
				j--;
			}
			a[j] = v;
		}
		return;
	}
	uint32_t h = n / 2;
	merge_sort(a, tmp, h);
	merge_sort(a + h, tmp, n - h);
	if (sort_cmp_item(any_unbox(a[h - 1]), any_unbox(a[h])) <= 0) {
		return; /* already in order */
	}
	uint32_t i = 0, j = h, k = 0;
	while (i < h && j < n)
		tmp[k++] = sort_cmp_item(any_unbox(a[i]), any_unbox(a[j])) <= 0 ? a[i++] : a[j++];
	while (i < h)
		tmp[k++] = a[i++];
	while (j < n)
		tmp[k++] = a[j++];
	memcpy(a, tmp, (size_t)n * sizeof *a);
}

/* the settings are taken (sort_begin) and the outer sort's put back (sort_end) around each sort */
typedef struct SortSaved {
	const char *field;
	uint32_t options;
	Any fn;
	bool equalSeen;
	const As3List *source;
	const As3List *fields, *fieldOptions;
} SortSaved;

static Any sort_item(Any a)
{
	return sortSource != NULL ? LIST_AT(sortSource, (uint32_t)a.u.n) : a;
}

static int sort_cmp_item(Any a, Any b)
{
	return sort_cmp(sort_item(a), sort_item(b));
}

static As3List *sort_run(As3List *l, const SortSaved *outer)
{
	for (uint32_t i = 0; l != NULL && i < l->length; i++)
		(void)LIST_AT(l, i); /* rectangles kept in their items (as3rt.h): made now, the sort moves the boxes */
	As3List *result = l;
	if (l == NULL || (l->length < 2 && !(sortOptions & 8))) {
		goto done;
	}
	uint32_t n = l->length, defined = 0;
	bool indexed = (sortOptions & 8) != 0;
	As3List *work = List_sized((int32_t)n), *tmp = List_sized((int32_t)n);
	for (uint32_t i = 0; i < n; i++)
		if (LIST_AT(l, i).tag != ANY_T_UNDEF) {
			LIST_PUT(work, defined++, indexed ? any_num(i) : LIST_AT(l, i));
		}
	uint32_t undefinedAt = defined;
	if (indexed) {
		for (uint32_t i = 0; i < n; i++)
			if (LIST_AT(l, i).tag == ANY_T_UNDEF) {
				LIST_PUT(work, undefinedAt++, any_num(i));
			}
	}
	sortSource = indexed ? l : NULL;
	sortEqualSeen = false;
	merge_sort(work->items, tmp->items, defined);
	sortSource = NULL;
	if ((sortOptions & 4) && sortEqualSeen) {
		result = NULL; /* UNIQUESORT with equal items: AS3 returns 0 (here null) and leaves the Array */
		goto done;
	}
	if (indexed) { /* RETURNINDEXEDARRAY: the indices in sorted order; the Array stays as it is */
		work->length = n;
		result = work;
		goto done;
	}
	for (uint32_t i = 0; i < defined; i++)
		LIST_PUT(l, i, LIST_AT(work, i));
	for (uint32_t i = defined; i < n; i++)
		LIST_PUT(l, i, ANY_UNDEF);
	list_sync(l);
done:
	sortField = outer->field, sortOptions = outer->options, sortFn = outer->fn;
	sortEqualSeen = outer->equalSeen, sortSource = outer->source;
	sortFields = outer->fields, sortFieldOptions = outer->fieldOptions;
	return result;
}

As3List *List_sort(As3List *l, int argc, ...)
{
	va_list ap;
	SortSaved outer = {sortField, sortOptions, sortFn, sortEqualSeen, sortSource, sortFields, sortFieldOptions};
	va_start(ap, argc);
	sortField = NULL, sortOptions = 0, sortFn = ANY_UNDEF, sortFields = NULL, sortFieldOptions = NULL;
	for (int i = 0; i < argc; i++) {
		Any a = va_arg(ap, Any);
		if (a.tag == ANY_T_NUM) {
			sortOptions = (uint32_t)a.u.n;
		} else if (a.tag == ANY_T_OBJ) {
			sortFn = a;
		}
	}
	va_end(ap);
	return sort_run(l, &outer);
}

As3List *List_sortOn(As3List *l, int argc, ...)
{
	va_list ap;
	SortSaved outer = {sortField, sortOptions, sortFn, sortEqualSeen, sortSource, sortFields, sortFieldOptions};
	va_start(ap, argc);
	sortField = NULL, sortOptions = 0, sortFn = ANY_UNDEF, sortFields = NULL, sortFieldOptions = NULL;
	for (int i = 0; i < argc; i++) {
		Any a = va_arg(ap, Any);
		if (a.tag == ANY_T_STR) {
			sortField = a.u.s;
		} else if (a.tag == ANY_T_NUM) {
			sortOptions = (uint32_t)a.u.n;
		} else if (a.tag == ANY_T_OBJ && a.u.p != NULL && as3_is_list_class(((As3Object *)a.u.p)->klass)) {
			/* the names, then (an Array again) the options of each name; the first one's options are
			   the sort's own (UNIQUESORT, RETURNINDEXEDARRAY) */
			const As3List *names = a.u.p;
			if (sortFields == NULL && i == 0) {
				sortFields = names;
			} else {
				sortFieldOptions = names;
				if (names->length > 0) {
					sortOptions = (uint32_t)any_to_num(LIST_AT(names, 0));
				}
			}
		}
	}
	va_end(ap);
	return sort_run(l, &outer);
}

/* a piece of split that is a number 0..4095 as as3_num_str writes it ("0", "7", "187"; not "07"): its
   shared string, no new block (strings never change). A tile map's CSV is a million such pieces
   (Snailiad's world map: a million blocks in one frame, 2026-11-26) */
static const char *split_small_number(const char *p, size_t n)
{
	if (n == 0 || n > 4 || (p[0] == '0' && n > 1)) {
		return NULL;
	}
	int v = 0;
	for (size_t i = 0; i < n; i++) {
		if (p[i] < '0' || p[i] > '9') {
			return NULL;
		}
		v = v * 10 + (p[i] - '0');
	}
	return v < SMALL_NUMS ? small_num_str(v) : NULL;
}

/* as3rt.h: a row of a tile map's CSV, without a String or an item of 8 bytes for each piece */
As3List *as3_split_nums(Any s, const char *sep, const As3Class *scope)
{
	if (s.tag != ANY_T_STR || s.u.s == NULL) { /* null, or an object with a split of its own */
		return any_to_obj(dyn_callv_in(scope, s, "split", 1, (Any[]){any_str(sep)}));
	}
	static int16_t *row; /* the pieces so far (malloc: no block) */
	static uint32_t room;
	uint32_t n = 0;
	for (const char *p = s.u.s;; p++) {
		/* the spaces around a number: Number() drops them (the rows of Level Up!'s map begin with " \t ", a Windows file's end with \r) */
		while (*p != *sep && (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n'))
			p++;
		bool minus = *p == '-';
		const char *q = p + minus, *digits = q;
		int32_t v = 0;
		while ((unsigned)(*q - '0') <= 9u && q - digits < 5)
			v = v * 10 + (*q++ - '0');
		while (*q != *sep && (*q == ' ' || *q == '\t' || *q == '\r' || *q == '\n'))
			q++;
		bool is = (*q == 0 || *q == *sep) && v <= 32767 && !(minus && v == 0); /* a short whole number ("" is 0) */
		if (is && n == room) {
			uint32_t more = room ? room * 2 : 1024;
			int16_t *r = realloc(row, more * sizeof *row);
			if (r != NULL) {
				row = r, room = more;
			} else {
				is = false;
			}
		}
		if (!is) { /* every piece as the program would read it */
			As3List *pieces = as3_str_split(s.u.s, sep, INT32_MAX), *out = List_new();
			for (uint32_t i = 0; i < pieces->length; i++)
				List_push(out, any_num(any_to_num(List_get(pieces, (int32_t)i))));
			return out;
		}
		row[n++] = (int16_t)(minus ? -v : v);
		p = q;
		if (*p == 0) {
			break;
		}
	}
	As3List *out = List_new();
	out->compact = 1;
	list_reserve_to(out, n, true);
	memcpy(out->items, row, n * sizeof *row);
	out->length = n;
	return out;
}

uint32_t List_pushShorts(As3List *l, const As3List *row, uint32_t i, uint32_t n)
{
	if (row == NULL || !row->compact || row->vector || row == l || l->vector || l->source != NULL) {
		return i;
	}
	if (n > row->length) {
		n = row->length;
	}
	const int16_t *from = (const int16_t *)(const void *)row->items;
	uint32_t end = i;
	while (end < n && from[end] >= 0)
		end++;
	if (end <= i) {
		return i;
	}
	if (l->items == NULL && l->length == 0) {
		l->compact = 1;
	}
	if (!l->compact) {
		return i;
	}
	list_reserve(l, l->length + (end - i));
	memcpy((int16_t *)(void *)l->items + l->length, from + i, (end - i) * sizeof *from);
	l->length += end - i;
	return end;
}

/* s.split() without a separator: [s] (code scan KS-13) */
As3List *as3_str_split1(const char *s)
{
	As3List *out = List_new();
	if (s != NULL) {
		List_push(out, any_str(s));
	}
	return out;
}

As3List *as3_str_split(const char *s, const char *sep, int32_t limit)
{
	As3List *out = List_new();
	if (s == NULL) {
		return out;
	}
	/* code scan KS-32: the limit is a uint in AS3 (-1 is 4294967295: no limit), and a null separator is
	   String(null), "null" (split() without one: as3rt.h as3_str_split1) */
	if (limit < 0) {
		limit = INT32_MAX;
	}
	if (sep == NULL) {
		sep = "null";
	}
	size_t k = strlen(sep);
	if (k == 0) {
		/* every character, not every byte ("\u00e4".split("") was 2 pieces: code scan KS-31). ADAPTATION: a
		   character outside the BMP is one piece (Flash splits it into its two UTF-16 halves, which UTF-8
		   text cannot hold) */
		for (int32_t i = 0; s[i] && (int32_t)out->length < limit;) {
			int32_t j = i + 1;
			while (((unsigned char)s[j] & 0xC0) == 0x80)
				j++;
			List_push(out, any_str(bytes_dup(s + i, (size_t)(j - i)))); /* i, j are byte offsets */
			i = j;
		}
		return out;
	}
	/* the pieces counted first: the list is made once at its size, and each piece (a string, never a short
	   number) is written into it directly. Through List_push (growth, boxing, the compact-list checks) a
	   CSV's million pieces were a fifth of Snailiad's world setup in Azahar (2026-11-26). */
	uint32_t pieces = 1;
	if (k == 1) {
		for (const char *q = s; *q; q++)
			pieces += *q == sep[0];
	} else {
		for (const char *q = s; (q = strstr(q, sep)) != NULL && (int32_t)pieces < limit; q += k)
			pieces++;
	}
	if (limit >= 0 && (int32_t)pieces > limit) {
		pieces = (uint32_t)limit;
	}
	list_widen(out);
	list_reserve(out, pieces);
	const char *p = s;
	/* a one-byte separator: the short numbers are read while the separator is looked for. A strchr, the digits
	   read again and a call for every "0" of a CSV were a fifth of that setup again (2026-12-03). The shared
	   number strings are no blocks: no barrier for them. */
	if (k == 1 && pieces > 1) {
		while (out->length < pieces) {
			const char *q = p;
			uint32_t v = 0;
			while ((unsigned)(*q - '0') <= 9u && *q != sep[0] && q - p < 4) /* the separator may be a digit */
				v = v * 10 + (uint32_t)(*q++ - '0');
			bool end = *q == 0;
			if (q == p || !(end || *q == sep[0]) || (p[0] == '0' && q - p > 1) || v >= SMALL_NUMS) {
				while (*q && *q != sep[0])
					q++;
				end = *q == 0;
				const char *piece = bytes_dup(p, (size_t)(q - p));
				out->items[out->length] = any_box(as3_wb_any_at(&out->items[out->length], any_str(piece)));
			} else {
				out->items[out->length] = any_box(any_str(small_num_str((int)v)));
			}
			out->length++;
			if (end) {
				return out;
			}
			p = q + 1;
		}
	}
	while ((int32_t)out->length < limit) {
		const char *hit = k == 1 ? strchr(p, sep[0]) : strstr(p, sep);
		size_t n = hit != NULL ? (size_t)(hit - p) : strlen(p);
		const char *small = split_small_number(p, n);
		const char *piece = small != NULL ? small : bytes_dup(p, n);
		if (out->length < out->capacity && !out->compact) {
			out->items[out->length++] = any_box_wb(any_str(piece));
		} else {
			List_push(out, any_str(piece));
		}
		if (hit == NULL) {
			break;
		}
		p = hit + k;
	}
	return out;
}

const int32_t *List_ints(const As3List *l)
{
	if (l == NULL || l->length == 0) {
		return NULL;
	}
	int32_t *out = as3_alloc(l->length * sizeof *out);
	for (uint32_t i = 0; i < l->length; i++)
		out[i] = AS3_INT(any_to_num(LIST_AT(l, i)));
	return out;
}

/* ---- Object as dictionary ---------------------------------------------------------------------- */

static uint32_t str_hash(const char *s)
{
	uint32_t h = 2166136261u;
	for (; *s; s++)
		h = (h ^ (unsigned char)*s) * 16777619u;
	return h;
}

static void dict_rehash(As3Dict *d, uint32_t buckets)
{
	d->buckets = as3_alloc_atomic(buckets * sizeof(int32_t));
	d->bucketCount = buckets;
	memset(d->buckets, 0xff, buckets * sizeof(int32_t));
	for (uint32_t i = 0; i < d->length; i++) {
		if (d->keys[i] == NULL) {
			continue;
		}
		uint32_t b = str_hash(d->keys[i]) & (buckets - 1);
		while (d->buckets[b] >= 0)
			b = (b + 1) & (buckets - 1);
		d->buckets[b] = (int32_t)i;
	}
}

/* new Dictionary(true): the entries whose key object the collector cleared go, before any lookup (a new
   object at the same address would find the dead one's entry). Once per collection. */
static void dict_purge(As3Dict *d)
{
	d->weakSweep = as3_gc_runs;
	if (d->keyObjects == NULL) {
		return;
	}
	bool gone = false;
	for (uint32_t i = 0; i < d->length; i++) {
		Any k = d->keyObjects[i];
		if (d->keys[i] != NULL && k.tag == ANY_T_RAW && *(void **)k.u.p == NULL) {
			d->keys[i] = NULL; /* a hole, as Dict_delete leaves it */
			d->values[i] = ANY_UNDEF;
			d->keyObjects[i] = ANY_UNDEF;
			gone = true;
		}
	}
	if (gone && d->buckets != NULL) {
		dict_rehash(d, d->bucketCount);
	}
}

static int32_t dict_find(const As3Dict *d, const char *key)
{
	if (d == NULL || key == NULL) {
		return -1;
	}
	if (d->weakKeys && d->weakSweep != as3_gc_runs) {
		dict_purge((As3Dict *)d);
	}
	if (d->buckets == NULL) {
		for (uint32_t i = 0; i < d->length; i++)
			if (d->keys[i] != NULL && (d->keys[i] == key || strcmp(d->keys[i], key) == 0)) {
				return (int32_t)i;
			}
		return -1;
	}
	uint32_t b = str_hash(key) & (d->bucketCount - 1);
	while (d->buckets[b] >= 0) {
		const char *k = d->keys[d->buckets[b]];
		if (k != NULL && strcmp(k, key) == 0) {
			return d->buckets[b];
		}
		b = (b + 1) & (d->bucketCount - 1);
	}
	return -1;
}

As3Dict *Dict_new(void)
{
	As3Dict *d = as3_alloc(sizeof *d);
	d->klass = &As3Dict_class;
	return d;
}

As3Dict *Dict_newWeak(bool weakKeys)
{
	As3Dict *d = Dict_new();
	d->weakKeys = weakKeys;
	d->weakSweep = as3_gc_runs;
	return d;
}

static const char *key_str(Any key)
{
	if (key.tag == ANY_T_STR) {
		return key.u.s;
	}
	if (key.tag == ANY_T_OBJ || key.tag == ANY_T_CLASS) { /* Dictionary: keyed by identity */
		char b[32];
		snprintf(b, sizeof b, "\001%p", key.u.p); /* no string the program makes starts with \001 */
		return as3_strdup(b);
	}
	const char *s = any_to_str(key);
	return s ? s : "null";
}

Any Dict_gets(const As3Dict *d, const char *key)
{
	int32_t i = dict_find(d, key);
	return i < 0 ? ANY_UNDEF : d->values[i];
}

Any Dict_get(const As3Dict *d, Any key)
{
	return Dict_gets(d, key_str(key));
}

Any Dict_sets(As3Dict *d, const char *key, Any value)
{
	int32_t i = dict_find(d, key);
	if (i >= 0) {
		AS3_STORE_WB_ANY(d->values[i], value);
		return value;
	}
	if (d->length == d->capacity) {
		uint32_t cap = d->capacity ? d->capacity * 2 : 4;
		const char **keys = as3_alloc(cap * sizeof *keys);
		Any *values = as3_alloc(cap * sizeof *values);
		if (d->length) {
			memcpy(keys, d->keys, d->length * sizeof *keys);
			memcpy(values, d->values, d->length * sizeof *values);
		}
		if (d->keyObjects != NULL) {
			Any *objs = as3_alloc(cap * sizeof *objs);
			memcpy(objs, d->keyObjects, d->length * sizeof *objs);
			d->keyObjects = objs;
		}
		d->keys = keys, d->values = values, d->capacity = cap;
	}
	d->keys[d->length] = AS3_WB(const char *, key);
	AS3_STORE_WB_ANY(d->values[d->length], value);
	d->length++;
	if (d->length > 8 && (d->buckets == NULL || d->length * 2 > d->bucketCount)) {
		uint32_t buckets = 32;
		while (buckets < d->length * 4)
			buckets *= 2;
		dict_rehash(d, buckets);
	} else if (d->buckets != NULL) {
		uint32_t b = str_hash(key) & (d->bucketCount - 1);
		while (d->buckets[b] >= 0)
			b = (b + 1) & (d->bucketCount - 1);
		d->buckets[b] = (int32_t)d->length - 1;
	}
	return value;
}

Any Dict_set(As3Dict *d, Any key, Any value)
{
	const char *k = key_str(key);
	Dict_sets(d, k, value);
	if (key.tag == ANY_T_OBJ || key.tag == ANY_T_CLASS) {
		if (d->keyObjects == NULL) {
			d->keyObjects = as3_alloc(d->capacity * sizeof *d->keyObjects); /* zeroed: ANY_UNDEF */
		}
		int32_t i = dict_find(d, k);
		if (d->weakKeys && key.tag == ANY_T_OBJ) {
			/* the key's object held weakly: a cell the collector clears (LSCAN-08); a class is static */
			Any old = d->keyObjects[i];
			void **cell = old.tag == ANY_T_RAW ? old.u.p : as3_gc_alloc(sizeof(void *), AS3_GC_WEAK);
			*cell = key.u.p;
			AS3_STORE_WB_ANY(d->keyObjects[i], any_raw(cell));
		} else {
			AS3_STORE_WB_ANY(d->keyObjects[i], key);
		}
	}
	return value;
}

As3Dict *Dict_of(int count, ...)
{
	As3Dict *d = Dict_new();
	va_list ap;
	va_start(ap, count);
	for (int i = 0; i < count; i++) {
		const char *key = va_arg(ap, const char *);
		Any value = va_arg(ap, Any);
		Dict_sets(d, key, value);
	}
	va_end(ap);
	return d;
}

bool Dict_has(const As3Dict *d, const char *key)
{
	return dict_find(d, key) >= 0;
}

bool Dict_delete(As3Dict *d, const char *key)
{
	int32_t i = dict_find(d, key);
	if (i < 0) {
		return true;
	}
	d->keys[i] = NULL; /* a hole: skipped by the loops, never reused */
	d->values[i] = ANY_UNDEF;
	if (d->keyObjects != NULL) {
		d->keyObjects[i] = ANY_UNDEF;
	}
	if (d->buckets != NULL) {
		dict_rehash(d, d->bucketCount);
	}
	return true;
}

/* ---- Function values ----------------------------------------------------------------------------- */

Any any_as_prim(Any v, char kind)
{
	switch (kind) {
	case 'i':
		return v.tag == ANY_T_NUM && v.u.n == (Number)(int32_t)v.u.n && !(v.u.n == 0 && signbit(v.u.n)) ? v : ANY_NULL;
	case 'u':
		return v.tag == ANY_T_NUM && v.u.n >= 0 && v.u.n <= 4294967295.0 && v.u.n == floor(v.u.n) && !(v.u.n == 0 && signbit(v.u.n)) ? v : ANY_NULL;
	case 'n':
		return v.tag == ANY_T_NUM ? v : ANY_NULL;
	case 's':
		return v.tag == ANY_T_STR ? v : ANY_NULL;
	case 'b':
		return v.tag == ANY_T_BOOL ? v : ANY_NULL;
	}
	return ANY_NULL;
}

static Any fromCharCode_thunk(void *self, int argc, const Any *argv)
{
	(void)self;
	StrBuf s = {0};
	for (int i = 0; i < argc; i++)
		sb_add(&s, as3_fromCharCode(AS3_INT(any_to_num(argv[i]))));
	return any_str(sb_done(&s));
}

const char *As3_dataRoot = ".";

static const char *read_whole(const char *path)
{
	FILE *f = fopen(path, "rb");
	if (f == NULL) {
		return NULL;
	}
	fseek(f, 0, SEEK_END);
	long n = ftell(f);
	fseek(f, 0, SEEK_SET);
	char *s = as3_alloc_atomic((size_t)(n > 0 ? n : 0) + 1);
	size_t got = n > 0 ? fread(s, 1, (size_t)n, f) : 0;
	s[got] = 0;
	fclose(f);
	return s;
}

/* a name for a file in the data folder: letters, digits, - _ . as they are, any other byte as %XX (a
   SharedObject name may hold / :). Every other byte became '_', so "a/b" and "a_b" were one file (code scan
   KS-42). A name of only those characters has the file name it had. legacy: the old name ('_'),
   NativeFile_readDataLegacy. */
static void data_path(char *out, size_t size, const char *name, bool legacy)
{
	char clean[400];
	size_t k = 0;
	for (const char *p = name ? name : ""; *p && k + 4 < sizeof clean; p++) {
		unsigned char ch = (unsigned char)*p;
		if ((ch >= 'a' && ch <= 'z') || (ch >= 'A' && ch <= 'Z') || (ch >= '0' && ch <= '9') || ch == '-' || ch == '_' || ch == '.') {
			clean[k++] = (char)ch;
		} else if (legacy) {
			clean[k++] = '_';
		} else {
			k += (size_t)snprintf(clean + k, sizeof clean - k, "%%%02X", ch);
		}
	}
	clean[k] = 0;
	snprintf(out, size, "%s/%s.sol", As3_dataRoot, clean);
}

const char *NativeFile_read(const char *path)
{
	extern const char *Embed_root;
	if (path == NULL) {
		return NULL;
	}
	while (path[0] == '.' && path[1] == '/')
		path += 2;
	char full[600];
	snprintf(full, sizeof full, "%s/%s", Embed_root, path[0] == '/' ? path + 1 : path);
	return read_whole(full);
}

static const char *data_read(const char *name, bool legacy)
{
	NativeFile_settle();
	char path[600];
	data_path(path, sizeof path, name, legacy);
	const char *text = read_whole(path);
	if (text == NULL) {
		/* a write stopped between its two renames (power off): the previous file is <name>.sol.old */
		char old[620];
		snprintf(old, sizeof old, "%s.old", path);
		text = read_whole(old);
	}
	return text;
}

/* the file under the name the data folder gave it before KS-42 (every other byte '_'): SharedObject reads a
   save of an older name with it (`localPath + "_" + name`, localPath "/"). Not for File: "a/b" would read
   the file "a_b". */
const char *NativeFile_readDataLegacy(const char *name)
{
	return data_read(name, true);
}

const char *NativeFile_readData(const char *name)
{
	return data_read(name, false);
}

/* the new text goes to <name>.sol.new first and takes the old file's place only when it was written
   and closed whole: "wb" on the save itself emptied it at once, and a short write (card full, removed)
   left a piece of the new save instead of the old one (audit EKT-01, 2026-11-25) */
static bool write_file(const char *path, const char *text)
{
	char tmp[620], old[620];
	snprintf(tmp, sizeof tmp, "%s.new", path);
	snprintf(old, sizeof old, "%s.old", path);
	FILE *f = fopen(tmp, "wb");
	if (f == NULL) {
		return false;
	}
	size_t n = strlen(text ? text : "");
	bool ok = fwrite(text ? text : "", 1, n, f) == n;
	ok = fflush(f) == 0 && ok;
	ok = fclose(f) == 0 && ok;
	if (!ok) {
		remove(tmp);
		return false;
	}
	/* rename does not replace a file on Windows (nor on every 3DS file system): the old one steps
	   aside to .old, the new one takes its name, then .old goes. With no <name>.sol, a .old there is
	   the last good save (readData reads it): it stays until the new one has taken its place. Before,
	   it was removed first, and a failed rename then left no save at all (audit DS-01, 2026-11-26). */
	FILE *cur = fopen(path, "rb");
	bool had = false;
	if (cur != NULL) {
		fclose(cur);
		remove(old);
		had = rename(path, old) == 0;
	}
	if (rename(tmp, path) != 0) {
		if (had) {
			rename(old, path);
		}
		remove(tmp);
		return false;
	}
	remove(old);
	return true;
}

/* the saves that wait for the background (as3rt.h): the files written in this run, each with its newest text */
void (*NativeFile_wake)(void);
void (*NativeFile_guard)(int lock, bool take);
#define SAVES 16
static struct {
	char path[600];
	char *volatile text; /* waits; NULL: nothing */
	volatile bool failed;
} saves[SAVES];
static int saveCount;
static volatile bool saveBusy;

static void save_guard(int lock, bool take)
{
	if (NativeFile_guard != NULL) {
		NativeFile_guard(lock, take);
	}
}

bool NativeFile_writeWaiting(void)
{
	save_guard(1, true); /* (a write of the other thread ends first) */
	save_guard(0, true);
	int at = 0;
	while (at < saveCount && saves[at].text == NULL)
		at++;
	char *text = NULL;
	if (at < saveCount) {
		saveBusy = true;
		text = saves[at].text;
		saves[at].text = NULL;
	}
	save_guard(0, false);
	bool any = text != NULL;
	if (any) {
		if (!write_file(saves[at].path, text)) {
			saves[at].failed = true;
		}
		free(text);
		saveBusy = false;
	}
	save_guard(1, false);
	return any;
}

void NativeFile_settle(void)
{
	while (NativeFile_writeWaiting()) {
	}
}

bool NativeFile_unsaved(void)
{
	for (int i = 0; i < saveCount; i++)
		if (saves[i].text != NULL) {
			return true;
		}
	return saveBusy;
}

bool NativeFile_writeData(const char *name, const char *text)
{
	char path[600];
	data_path(path, sizeof path, name, false);
	text = text ? text : "";
	int at = 0;
	while (at < saveCount && strcmp(saves[at].path, path) != 0)
		at++;
	if (NativeFile_wake != NULL && at < saveCount && !saves[at].failed) {
		size_t n = strlen(text) + 1;
		char *copy = malloc(n);
		if (copy != NULL) {
			memcpy(copy, text, n);
			save_guard(0, true);
			char *before = saves[at].text;
			saves[at].text = copy;
			save_guard(0, false);
			free(before);
			NativeFile_wake();
			return true;
		}
	}
	NativeFile_settle();
	save_guard(1, true);
	bool ok = write_file(path, text);
	save_guard(1, false);
	if (at < saveCount) {
		saves[at].failed = !ok;
	} else if (ok && NativeFile_wake != NULL && saveCount < SAVES) {
		snprintf(saves[at].path, sizeof saves[at].path, "%s", path);
		save_guard(0, true);
		saveCount++;
		save_guard(0, false);
	}
	return ok;
}

/* File.deleteFile / moveTo: the file goes (it was emptied before, and an empty file still exists;
   audit AUD-039, T_AuditFile) */
bool NativeFile_deleteData(const char *name)
{
	NativeFile_settle();
	char path[600];
	data_path(path, sizeof path, name, false);
	char old[620];
	snprintf(old, sizeof old, "%s.old", path);
	bool hadOld = remove(old) == 0; /* else readData would bring it back */
	return remove(path) == 0 || hadOld;
}

/* SharedObject's text form of a ByteArray: its bytes as lower-case hex digits, at once. The AS3 loop made a
   two-character string per byte and an Array of them (Snailiad's save: 40 % of the save frame's
   allocations; audit, 2026-11-26) */
const char *NativeFile_hexOf(Any bytes)
{
	static const char digits[] = "0123456789abcdef";
	As3Bytes *b = bytes.tag == ANY_T_OBJ && bytes.u.p != NULL && as3_is_bytes_class(((As3Object *)bytes.u.p)->klass) ? bytes.u.p : NULL;
	if (b == NULL) {
		return NULL;
	}
	char *out = as3_alloc_atomic((size_t)b->length * 2 + 1);
	for (uint32_t i = 0; i < b->length; i++) {
		unsigned char c = (unsigned char)As3Bytes_get(b, (int32_t)i);
		out[i * 2] = digits[c >> 4];
		out[i * 2 + 1] = digits[c & 15];
	}
	out[(size_t)b->length * 2] = '\0';
	return out;
}

static int hex_digit(unsigned char c)
{
	return c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10 : c >= 'A' && c <= 'F' ? c - 'A' + 10 : -1;
}

/* ... and back: `count` bytes from the hex digits at UTF-16 position `at` of s, in a new ByteArray at
   position 0. null when one of them is not a hex digit or the text ends first: the caller then reads them
   as before (parseInt's rules for such text) */
Any NativeFile_bytesOfHex(const char *s, int32_t at, int32_t count)
{
	if (s == NULL || at < 0 || count < 0) {
		return ANY_NULL;
	}
	int32_t b0 = byte_of(s, at);
	size_t len = strlen(s);
	if ((size_t)b0 > len || len - (size_t)b0 < (size_t)count * 2) {
		return ANY_NULL;
	}
	const unsigned char *p = (const unsigned char *)s + b0;
	for (int32_t i = 0; i < count * 2; i++)
		if (hex_digit(p[i]) < 0) {
			return ANY_NULL;
		}
	As3Bytes *out = As3Bytes_new();
	As3Bytes_set_length(out, (uint32_t)count);
	for (int32_t i = 0; i < count; i++)
		As3Bytes_set(out, i, hex_digit(p[i * 2]) << 4 | hex_digit(p[i * 2 + 1]));
	out->position = 0;
	return any_obj(out);
}

/* lib EventDispatcher: an error no listener caught. Flash Player (release) goes on silently; one line
   on stderr per different message (the first 50), so a test still sees it */
void NativeError_uncaught(Any error)
{
	/* each different message once with the time it first came, then again at its 10th, 100th, 1000th...
	   time, with the count: a message that comes every frame is told apart from one that came once
	   (audit OF-02, 2026-11-25). The texts are the C heap's (a static array is not a collector root). */
	static char *seen[50];
	static uint32_t times[50];
	static int seenCount;
	const char *text = any_String(error);
	text = text != NULL ? text : "null";
	for (int i = 0; i < seenCount; i++)
		if (strcmp(seen[i], text) == 0) {
			uint32_t n = ++times[i];
			if (n == 10 || n == 100 || n == 1000 || n == 10000 || n == 100000) {
				fprintf(stderr, "as3: uncaught error in an event listener, %lu times so far (now t=%ld ms): %s\n",
					(unsigned long)n, (long)as3_getTimer(), text);
			}
			return;
		}
	if (seenCount >= 50) {
		return;
	}
	size_t len = strlen(text);
	seen[seenCount] = malloc(len + 1);
	if (seen[seenCount] == NULL) {
		return;
	}
	memcpy(seen[seenCount], text, len + 1);
	times[seenCount++] = 1;
	fprintf(stderr, "as3: uncaught error in an event listener (Flash Player goes on; first at t=%ld ms): %s\n",
		(long)as3_getTimer(), text);
	if (as3_problemHook != NULL) {
		as3_problemHook("error", text);
	}
}

void NativeGc_frameEnd(void)
{
	as3_gc_minor_at_safe_point();
}
/* as3rt.h: the wall clock of a recorded play */
int64_t As3_dateStart = -1;
void (*as3_problemHook)(const char *kind, const char *text);

static const char *const *screenTexts;

void NativeText_setScreen(const char *const *pairs)
{
	screenTexts = pairs;
}

const char *NativeText_screen(const char *text)
{
	for (const char *const *p = screenTexts; p != NULL && text != NULL && p[0] != NULL; p += 2) {
		if (strcmp(text, p[0]) == 0) {
			return p[1];
		}
	}
	return text;
}

Number NativeClock_now(void)
{
	/* seconds from the C library; the milliseconds within the second from the frame clock */
	if (As3_dateStart >= 0) {
		return (Number)(As3_dateStart + as3_getTimer());
	}
	return (Number)time(NULL) * 1000.0 + (Number)(as3_getTimer() % 1000);
}

Any as3_fromCharCode_value(void)
{
	return any_fn4(NULL, (void *)as3_fromCharCode, fromCharCode_thunk, 0);
}

As3List *List_toVector(const As3List *src, const char *t)
{
	As3List *out = Vector_make(List_new(), false);
	for (uint32_t i = 0; src != NULL && i < src->length; i++) {
		Any v = LIST_AT(src, i);
		if (strcmp(t, "Number") == 0) {
			v = any_num(any_to_num(v));
		} else if (strcmp(t, "int") == 0) {
			v = any_num(AS3_INT(any_to_num(v)));
		} else if (strcmp(t, "uint") == 0) {
			v = any_num((Number)(uint32_t)AS3_INT(any_to_num(v)));
		} else if (strcmp(t, "String") == 0) {
			v = any_str(any_coerce_str(v));
		} else if (strcmp(t, "Boolean") == 0) {
			v = any_bool(any_to_bool(v));
		}
		List_push(out, v);
	}
	return out;
}

Any as3_as_value(Any value, Any classValue)
{
	return as3_is_value(value, classValue) ? value : ANY_NULL;
}

void *as3_cast_fail(Any value, const char *name)
{
	const char *what = any_to_str(value);
	as3_throw(as3_make_error("TypeError", AS3_CAT("Error #1034: Type Coercion failed: cannot convert ", what != NULL ? what : "null", " to ", name, "."), 1034));
	return NULL;
}

bool as3_is_value(Any value, Any classValue)
{
	/* a class the runtime names by a string, or its class object without a C class (as3_builtin_class:
	   int, String...; code scan KS-07) */
	const char *n = classValue.tag == ANY_T_STR ? classValue.u.s :
		classValue.tag == ANY_T_CLASS && (const As3Class *)classValue.u.p >= builtinMade &&
		(const As3Class *)classValue.u.p < builtinMade + builtinMadeCount ? ((const As3Class *)classValue.u.p)->name : NULL;
	if (classValue.tag == ANY_T_CLASS && classValue.u.p == (void *)&As3Dict_class) {
		n = "Object";
	}
	if (n != NULL) {
		if (!strcmp(n, "Number")) { return value.tag == ANY_T_NUM; }
		if (!strcmp(n, "int")) { return value.tag == ANY_T_NUM && value.u.n == (Number)(int32_t)value.u.n; }
		if (!strcmp(n, "uint")) { return value.tag == ANY_T_NUM && value.u.n >= 0 && value.u.n <= 4294967295.0 && value.u.n == floor(value.u.n); }
		if (!strcmp(n, "String")) { return value.tag == ANY_T_STR; }
		if (!strcmp(n, "Boolean")) { return value.tag == ANY_T_BOOL; }
		if (!strcmp(n, "Object")) { return value.tag != ANY_T_UNDEF && value.tag != ANY_T_NULL; }
	}
	const void *k = any_to_classref(classValue);
	if (n != NULL && strcmp(n, "Class") == 0) {
		return value.tag == ANY_T_CLASS;
	}
	if (k == NULL || value.tag != ANY_T_OBJ) {
		return false;
	}
	if (as3_is(value.u.p, (const As3Class *)k)) {
		return true;
	}
	for (const As3InterfaceInfo *i = As3_interfaceTable; i != NULL && i->klass != NULL; i++) {
		if (i->klass == k) {
			return i->is(value.u.p);
		}
	}
	return false;
}

Any any_fn4(const void *self, void *fn, As3Thunk thunk, int32_t length)
{
	if (fn == NULL) {
		return ANY_NULL;
	}
	As3Closure *c = as3_alloc(sizeof *c);
	c->klass = &As3Closure_class;
	c->self = (void *)self;
	c->fn = fn;
	c->thunk = thunk;
	c->length = length;
	return any_obj(c);
}

/* A static method as a value (`FlxU.solveXCollision`, self NULL): one Function for each method, as in
   Flash (`C.m === C.m`). Flixel's collide gave two of them to the quad tree at every call: 219 936 new
   closures in a Snailiad replay (audit CALLBACK_CARPISMA_FONT_SES, 2026-11-26). A method of an object is
   not kept here (that would keep the object alive), nor a function expression (any_fn4 with its length:
   each evaluation is a new Function in AS3). The table is a root; a slot taken by another method is
   replaced (the old value stays valid wherever it was kept). */
enum { STATIC_FNS = 128 };
static As3Closure *staticFns[STATIC_FNS];

Any any_fn3(const void *self, void *fn, As3Thunk thunk)
{
	if (self != NULL || fn == NULL) {
		return any_fn4(self, fn, thunk, -1);
	}
	static bool rooted = false;
	if (!rooted) {
		as3_gc_add_root(staticFns, sizeof staticFns);
		rooted = true;
	}
	uintptr_t h = (uintptr_t)fn;
	As3Closure **slot = &staticFns[(h >> 2 ^ h >> 9) % STATIC_FNS];
	As3Closure *c = *slot;
	/* its thunk is filled in at its first call (callv_this): a NULL one asked for is the same method */
	if (c == NULL || c->fn != fn || (thunk != NULL && c->thunk != thunk)) {
		c = any_fn4(NULL, fn, thunk, -1).u.p;
		*slot = c;
	}
	return any_obj(c);
}

/* ---- NativeWeak (tools/as2c/lib_native/NativeWeak.as): a listener whose object is held weakly ------
   A method closure (length -1: made by any_fn3 for obj.method) is kept as its function plus a weak cell
   (as3gc.c AS3_GC_WEAK) for its object: once nothing else holds the object, the collection clears the
   cell and the listener is gone (flash.events.EventDispatcher: useWeakReference, and the Stage's method
   listeners). A function expression is not a method closure: NULL, the caller keeps it strongly. */
typedef struct WeakListener {
	void **cell;    /* AS3_GC_WEAK block: the object */
	void *fn;
	As3Thunk thunk;
} WeakListener;

Any NativeWeak_hold(Any listener)
{
	if (listener.tag != ANY_T_OBJ || listener.u.p == NULL || ((As3Object *)listener.u.p)->klass != &As3Closure_class) {
		return ANY_NULL;
	}
	As3Closure *c = listener.u.p;
	if (c->length != -1 || c->self == NULL) {
		return ANY_NULL;
	}
	WeakListener *w = as3_alloc(sizeof *w);
	w->cell = as3_gc_alloc(sizeof(void *), AS3_GC_WEAK);
	*w->cell = c->self;
	w->fn = c->fn;
	w->thunk = c->thunk;
	return any_raw(w);
}

Any NativeWeak_get(Any holder)
{
	WeakListener *w = holder.tag == ANY_T_RAW ? holder.u.p : NULL;
	if (w == NULL || *w->cell == NULL) {
		return ANY_NULL;
	}
	return any_fn3(*w->cell, w->fn, w->thunk);
}

bool NativeWeak_same(Any holder, Any listener)
{
	WeakListener *w = holder.tag == ANY_T_RAW ? holder.u.p : NULL;
	if (w == NULL || listener.tag != ANY_T_OBJ || listener.u.p == NULL || ((As3Object *)listener.u.p)->klass != &As3Closure_class) {
		return false;
	}
	As3Closure *c = listener.u.p;
	return *w->cell != NULL && c->self == *w->cell && c->fn == w->fn;
}

static Any as3_this_next = {0};

Any as3_take_this(void)
{
	Any t = as3_this_next;
	as3_this_next = ANY_UNDEF;
	return t;
}

static As3Closure *closure_of(Any a)
{
	if (a.tag == ANY_T_OBJ && ((As3Object *)a.u.p)->klass == &As3Closure_class) {
		return a.u.p;
	}
	return NULL;
}

void *as3_closure_self(Any a)
{
	As3Closure *c = closure_of(a);
	return c ? c->self : NULL;
}

void *as3_closure_fn(Any a)
{
	As3Closure *c = closure_of(a);
	return c ? c->fn : NULL;
}

static void as3_tramp0(void *closure)
{
	any_callv(any_obj(closure), 0, NULL);
}

static bool as3_tramp2(void *closure, void *a, void *b)
{
	Any args[2] = {any_obj(a), any_obj(b)};
	return any_to_bool(any_callv(any_obj(closure), 2, args));
}

static void as3_trampAnim(void *closure, const char *name, uint32_t frame, uint32_t index)
{
	Any args[3] = {any_str(name), any_num(frame), any_num(index)};
	any_callv(any_obj(closure), 3, args);
}

As3CallbackRaw as3_to_callback(Any f, int kind)
{
	As3CallbackRaw r = {NULL, NULL};
	As3Closure *c = closure_of(f);
	if (c == NULL) {
		return r;
	}
	r.self = c;
	r.fn = kind == 0 ? (void *)as3_tramp0 : kind == 2 ? (void *)as3_tramp2 : (void *)as3_trampAnim;
	return r;
}

Any as3_callback_value(void *self, void *fn)
{
	if (fn == NULL) {
		return ANY_NULL;
	}
	if (fn == (void *)as3_tramp0 || fn == (void *)as3_tramp2 || fn == (void *)as3_trampAnim) {
		return any_obj(self); /* the closure itself: `tile.callback == TileData.conveyer` compares it */
	}
	return any_fn3(self, fn, NULL);
}

/* the thunk of a method, from the reflection table. Remembered by the function's address: the search
   goes over every method of every class, and it ran at the first call of every new method closure
   (Flixel's collide hands the quad tree a new one each time, PlayState binds a dozen each frame): 5 %
   of Snailiad's play in Azahar (callv_this, 2026-11-26). */
enum { THUNK_CACHE = 1024 };
static struct {
	void *fn;
	As3Thunk thunk;
} thunkCache[THUNK_CACHE];

static As3Thunk thunk_of_fn(void *fn)
{
	uintptr_t h = (uintptr_t)fn;
	uint32_t k = (uint32_t)((h >> 2) ^ (h >> 12)) % THUNK_CACHE;
	if (thunkCache[k].fn == fn && fn != NULL) {
		return thunkCache[k].thunk;
	}
	As3Thunk found = NULL;
	for (const As3ClassInfo *ci = As3_reflectTable; ci != NULL && ci->klass != NULL && found == NULL; ci++)
		for (uint32_t i = 0; i < ci->methodCount; i++)
			if (ci->methods[i].fn == fn) {
				found = ci->methods[i].thunk;
				break;
			}
	thunkCache[k].fn = fn;
	thunkCache[k].thunk = found;
	return found;
}

static Any callv_this(Any f, Any thisArg, int argc, const Any *argv);

Any any_callv(Any f, int argc, const Any *argv)
{
	return callv_this(f, ANY_UNDEF, argc, argv);
}

/* Function.length of a function value */
static int32_t closure_length(As3Closure *c)
{
	if (c->length >= 0) {
		return c->length;
	}
	for (const As3ClassInfo *ci = As3_reflectTable; ci != NULL && ci->klass != NULL; ci++)
		for (uint32_t i = 0; i < ci->methodCount; i++)
			if (ci->methods[i].fn == c->fn) {
				return ci->methods[i].length;
			}
	return 0;
}

static Any callv_this(Any f, Any thisArg, int argc, const Any *argv)
{
	As3Closure *c = closure_of(f);
	if (c == NULL) {
		as3_warn("call of a value that is not a function", any_to_str(f) ? any_to_str(f) : "null");
		return ANY_UNDEF;
	}
	if (c->thunk == NULL) {
		c->thunk = thunk_of_fn(c->fn);
	}
	if (c->thunk != NULL) {
		as3_this_next = thisArg;
		Any r = c->thunk(c->self, argc, argv);
		as3_this_next = ANY_UNDEF;
		return r;
	}
	if (argc == 0) { /* no description of the function: only the plain callback shape can be called */
		((void (*)(void *))c->fn)(c->self);
		return ANY_UNDEF;
	}
	as3_warn("call of a function value with arguments, but as2c made no thunk for it", "any_call");
	return ANY_UNDEF;
}

/* ---- Math functions as values --------------------------------------------------------------------- */

static Number m_floor(Number a) { return floor(a); }
static Number m_ceil(Number a) { return ceil(a); }
static Number m_round(Number a) { return Math_round(a); }
static Number m_abs(Number a) { return fabs(a); }
static Number m_sqrt(Number a) { return sqrt(a); }
static Number m_sin(Number a) { return sin(a); }
static Number m_cos(Number a) { return cos(a); }
static Number m_tan(Number a) { return tan(a); }
static Number m_asin(Number a) { return asin(a); }
static Number m_acos(Number a) { return acos(a); }
static Number m_atan(Number a) { return atan(a); }
static Number m_exp(Number a) { return exp(a); }
static Number m_log(Number a) { return log(a); }
static Number m_atan2(Number a, Number b) { return atan2(a, b); }
static Number m_pow(Number a, Number b) { return Math_pow(a, b); }
static Number m_min(Number a, Number b) { return Math_min(a, b); }
static Number m_max(Number a, Number b) { return Math_max(a, b); }

static Any math_thunk1(void *self, int argc, const Any *argv)
{
	Number (*f)(Number) = (Number (*)(Number))self;
	return any_num(f(argc > 0 ? any_to_num(argv[0]) : NAN));
}

static Any math_thunk2(void *self, int argc, const Any *argv)
{
	Number (*f)(Number, Number) = (Number (*)(Number, Number))self;
	return any_num(f(argc > 0 ? any_to_num(argv[0]) : NAN, argc > 1 ? any_to_num(argv[1]) : NAN));
}

static Any math_random_thunk(void *self, int argc, const Any *argv)
{
	(void)self, (void)argc, (void)argv;
	return any_num(Math_random());
}

Any as3_math_fn(const char *name)
{
	static const struct { const char *name; void *fn; int args; } fns[] = {
		{"floor", (void *)m_floor, 1}, {"ceil", (void *)m_ceil, 1}, {"round", (void *)m_round, 1},
		{"abs", (void *)m_abs, 1}, {"sqrt", (void *)m_sqrt, 1}, {"sin", (void *)m_sin, 1},
		{"cos", (void *)m_cos, 1}, {"tan", (void *)m_tan, 1}, {"asin", (void *)m_asin, 1},
		{"acos", (void *)m_acos, 1}, {"atan", (void *)m_atan, 1}, {"exp", (void *)m_exp, 1},
		{"log", (void *)m_log, 1}, {"atan2", (void *)m_atan2, 2}, {"pow", (void *)m_pow, 2},
		{"min", (void *)m_min, 2}, {"max", (void *)m_max, 2},
	};
	if (name != NULL && strcmp(name, "random") == 0) {
		return any_fn4(NULL, (void *)Math_random, math_random_thunk, 0);
	}
	for (size_t i = 0; name != NULL && i < sizeof fns / sizeof fns[0]; i++)
		if (strcmp(fns[i].name, name) == 0) {
			/* the C function travels as the closure's self: the thunk calls it */
			return any_fn4(fns[i].fn, fns[i].fn, fns[i].args == 1 ? math_thunk1 : math_thunk2, fns[i].args);
		}
	return ANY_UNDEF;
}

/* ---- XML ----------------------------------------------------------------------------------------------- */

/* the children of an element without any (most of a map's are so): one list for all, never written (xml_push) */
static As3List xmlNoChildren = {.klass = &As3List_class};

static As3Xml *xml_new(const char *name)
{
	As3Xml *x = as3_alloc(sizeof *x);
	x->klass = &As3Xml_class;
	x->name = name;
	x->text = "";
	x->childList = &xmlNoChildren;
	return x;
}

static void xml_push(As3Xml *x, Any child)
{
	if (x->childList == &xmlNoChildren) {
		As3List *own = List_new();
		AS3_STORE_WB(As3List *, x->childList, own);
	}
	List_push(x->childList, child);
}

static const char *xml_unescape(const char *s, size_t n)
{
	if (memchr(s, '&', n) == NULL) {
		return bytes_dup(s, n);
	}
	char *out = as3_alloc_atomic(n + 1), *q = out;
	for (size_t i = 0; i < n; i++) {
		if (s[i] == '&') {
			static const struct { const char *ent; char ch; } ents[] = {{"&lt;", '<'}, {"&gt;", '>'}, {"&amp;", '&'}, {"&quot;", '"'}, {"&apos;", '\''}};
			bool done = false;
			for (unsigned k = 0; k < 5 && !done; k++) {
				size_t len = strlen(ents[k].ent);
				if (i + len <= n && strncmp(s + i, ents[k].ent, len) == 0) {
					*q++ = ents[k].ch;
					i += len - 1;
					done = true;
				}
			}
			if (done) {
				continue;
			}
		}
		*q++ = s[i];
	}
	*q = 0;
	return out;
}

/* THE NAMES OF ONE TEXT: a map file has a few dozen element and attribute names, thousands of times each. One string
   for each (a string never changes). On the stack while a text is read: the collector sees them there. */
#define XML_NAMES 128
typedef struct {
	const char *names[XML_NAMES];
} XmlNames;

static const char *xml_name(XmlNames *t, const char *s, size_t n)
{
	uint32_t h = 2166136261u;
	for (size_t i = 0; i < n; i++)
		h = (h ^ (uint8_t)s[i]) * 16777619u;
	const char **at = &t->names[(h ^ h >> 11) & (XML_NAMES - 1)];
	if (*at == NULL || strncmp(*at, s, n) != 0 || (*at)[n] != 0) {
		*at = bytes_dup(s, n);
	}
	return *at;
}

/* a value: a whole number 0..4095 as it is written ("17", not "007") is the shared string of that number, which also
   gives the number back without being read (small_num_of) */
static const char *xml_value(const char *s, size_t n)
{
	if (n > 0 && n <= 4 && (s[0] != '0' || n == 1)) {
		int v = 0;
		size_t i = 0;
		while (i < n && s[i] >= '0' && s[i] <= '9')
			v = v * 10 + (s[i++] - '0');
		if (i == n && v < SMALL_NUMS) {
			return small_num_str(v);
		}
	}
	if (n == 0) {
		return "";
	}
	return xml_unescape(s, n);
}

static void xml_skip_ws(const char **p)
{
	while (**p == ' ' || **p == '\t' || **p == '\n' || **p == '\r')
		(*p)++;
}

As3Again *as3_again(void **cell)
{
	return cell != NULL ? AS3_WB(As3Again *, *cell) : NULL;
}

void **as3_again_hold(const char *text, uint32_t bytes, void *made)
{
	char *own = as3_alloc_atomic((size_t)bytes + 1);
	memcpy(own, text, bytes);
	own[bytes] = 0;
	As3Again *a = as3_alloc(sizeof *a);
	AS3_STORE_WB(const char *, a->text, own);
	AS3_STORE_WB(void *, a->made, made);
	void **cell = as3_gc_alloc(sizeof(void *), AS3_GC_WEAK);
	*cell = a;
	return cell;
}

static void xml_add_attr(As3Xml *x, const char *name, const char *value)
{
	const char **names = as3_alloc((x->attrCount + 1) * sizeof *names);
	const char **values = as3_alloc((x->attrCount + 1) * sizeof *values);
	if (x->attrCount) {
		memcpy(names, x->attrNames, x->attrCount * sizeof *names);
		memcpy(values, x->attrValues, x->attrCount * sizeof *values);
	}
	names[x->attrCount] = AS3_WB(const char *, name); /* stored after another block was made: the barrier */
	values[x->attrCount] = AS3_WB(const char *, value);
	x->attrNames = names, x->attrValues = values;
	x->attrCount++;
}

/* the first attributes of x: one block, the names and then the values (xml_add_attr makes two of it when one is added) */
static void xml_attrs(As3Xml *x, const char *const *names, const char *const *values, uint32_t n)
{
	const char **t = as3_alloc(2 * n * sizeof *t);
	for (uint32_t i = 0; i < n; i++) {
		t[i] = AS3_WB(const char *, names[i]); /* made before this block: the barrier */
		t[n + i] = AS3_WB(const char *, values[i]);
	}
	x->attrNames = t, x->attrValues = t + n;
	x->attrCount = n;
}

#define XML_ATTRS 24 /* this many are read before their tables are made, once; the rest one by one */
static As3Xml *xml_element(const char **pp, XmlNames *known)
{
	/* the characters that end a name: one look each */
	static const uint8_t ends[256] = {[0] = 3, [' '] = 3, ['\t'] = 1, ['\n'] = 1, ['\r'] = 1, ['>'] = 3, ['/'] = 3, ['='] = 2};
	const char *p = *pp;
	/* skip prolog, comments, doctype */
	for (;;) {
		xml_skip_ws(&p);
		if (p[0] != '<' || (p[1] != '?' && p[1] != '!')) {
			break;
		}
		if (p[1] == '?') {
			const char *e = strstr(p, "?>");
			p = e ? e + 2 : p + strlen(p);
		} else if (strncmp(p, "<!--", 4) == 0) {
			const char *e = strstr(p, "-->");
			p = e ? e + 3 : p + strlen(p);
		} else {
			const char *e = strchr(p, '>');
			p = e ? e + 1 : p + strlen(p);
		}
	}
	if (*p != '<') {
		*pp = p;
		return NULL;
	}
	p++;
	const char *n0 = p;
	while ((ends[(uint8_t)*p] & 1) == 0)
		p++;
	As3Xml *x = xml_new(xml_name(known, n0, (size_t)(p - n0)));
	const char *names[XML_ATTRS], *values[XML_ATTRS];
	uint32_t attrs = 0;
	for (;;) {
		xml_skip_ws(&p);
		if (*p == 0 || *p == '>' || *p == '/') {
			break;
		}
		const char *a0 = p;
		while ((ends[(uint8_t)*p] & 2) == 0)
			p++;
		const char *aname = xml_name(known, a0, (size_t)(p - a0));
		xml_skip_ws(&p);
		const char *value = "";
		if (*p == '=') {
			p++;
			xml_skip_ws(&p);
			char quote = *p;
			if (quote == '"' || quote == '\'') {
				const char *v0 = ++p;
				while (*p && *p != quote)
					p++;
				value = xml_value(v0, (size_t)(p - v0));
				if (*p) {
					p++;
				}
			}
		}
		if (attrs < XML_ATTRS) {
			names[attrs] = aname, values[attrs++] = value;
			continue;
		}
		if (x->attrCount == 0) {
			xml_attrs(x, names, values, attrs);
		}
		xml_add_attr(x, aname, value);
	}
	if (x->attrCount == 0 && attrs > 0) {
		xml_attrs(x, names, values, attrs);
	}
	if (*p == '/') { /* <a ... /> */
		p++;
		if (*p == '>') {
			p++;
		}
		*pp = p;
		return x;
	}
	if (*p == '>') {
		p++;
	}
	for (;;) {
		const char *t0 = p;
		xml_skip_ws(&p); /* the spaces between two elements are no text: not copied */
		if (*p && *p != '<') {
			const char *e = strchr(p, '<');
			p = e ? e : p + strlen(p);
			const char *t = xml_unescape(t0, (size_t)(p - t0));
			if (x->text[0]) {
				t = AS3_CAT(x->text, t);
			}
			AS3_STORE_WB(const char *, x->text, t);
		}
		if (*p == 0) {
			break;
		}
		if (p[1] == '/') {
			const char *e = strchr(p, '>');
			p = e ? e + 1 : p + strlen(p);
			break;
		}
		if (p[1] == '!' && strncmp(p, "<![CDATA[", 9) == 0) {
			const char *e = strstr(p, "]]>");
			size_t n = e ? (size_t)(e - p - 9) : strlen(p + 9);
			x->text = AS3_CAT(x->text, bytes_dup(p + 9, (size_t)n));
			p = e ? e + 3 : p + strlen(p);
			continue;
		}
		/* a comment may be the last thing in its element, or have text after it. Skipped by xml_element, which wants an element
		   next, the closing tag was read as one and the whole rest stood a level too deep (Level Up!: 4 of 39 scenes) */
		bool comment = p[1] == '!' && strncmp(p, "<!--", 4) == 0;
		if (comment || p[1] == '?') {
			const char *e = strstr(p, comment ? "-->" : "?>");
			p = e ? e + (comment ? 3 : 2) : p + strlen(p);
			continue;
		}
		As3Xml *child = xml_element(&p, known);
		if (child == NULL) {
			break;
		}
		child->parentNode = x;
		xml_push(x, any_obj(child));
	}
	*pp = p;
	return x;
}

static As3Xml *xml_read(const char *text)
{
	const char *p = text;
	XmlNames known = {{NULL}};
	As3Xml *x = xml_element(&p, &known);
	return x ? x : xml_new("");
}

As3Xml *Xml_parse(const char *text)
{
	if (text == NULL) {
		return xml_new("");
	}
	size_t n = strlen(text);
	if (n < AS3_AGAIN_MIN || n > AS3_AGAIN_MAX) {
		return xml_read(text);
	}
	/* as3rt.h: the same again. A text seen once is only its length and a few of its bytes */
	static struct {
		uint32_t bytes, some;
		void **cell;
	} seen[AS3_AGAIN];
	static unsigned next;
	uint32_t some = 2166136261u;
	for (size_t i = 0; i < n; i += n / 256)
		some = (some ^ (uint8_t)text[i]) * 16777619u;
	unsigned k = 0;
	while (k < AS3_AGAIN && (seen[k].bytes != n || seen[k].some != some))
		k++;
	if (k == AS3_AGAIN) {
		k = next++ % AS3_AGAIN;
		seen[k].bytes = (uint32_t)n, seen[k].some = some;
		seen[k].cell = NULL;
		return xml_read(text);
	}
	As3Again *a = as3_again(seen[k].cell);
	if (a != NULL && memcmp(a->text, text, n) == 0) {
		return Xml_copy(a->made);
	}
	As3Xml *x = xml_read(text);
	seen[k].cell = as3_again_hold(text, (uint32_t)n, Xml_copy(x));
	return x;
}

const char *Xml_attr(const As3Xml *x, const char *name)
{
	if (name == NULL) {
		name = "null"; /* attribute(null): the attribute named "null", as String(null) (code scan KS-41) */
	}
	for (uint32_t i = 0; x != NULL && i < x->attrCount; i++)
		if (x->attrNames[i][0] == name[0] && strcmp(x->attrNames[i], name) == 0) {
			return x->attrValues[i];
		}
	return "";
}

const char *Xml_setAttr(As3Xml *x, const char *name, const char *value)
{
	if (x == NULL) {
		return value;
	}
	if (value == NULL) {
		value = "null";
	}
	if (name == NULL) {
		name = "null";
	}
	for (uint32_t i = 0; i < x->attrCount; i++)
		if (strcmp(x->attrNames[i], name) == 0) {
			x->attrValues[i] = AS3_WB(const char *, value);
			return value;
		}
	xml_add_attr(x, name, value);
	return value;
}

As3List *Xml_children(const As3Xml *x)
{
	/* a copy: AS3 code appends to the node while it loops over its children */
	return x ? List_slice(x->childList, 0, 0x7fffffff) : List_new();
}

As3List *Xml_elements(const As3Xml *x, const char *name)
{
	if (name == NULL || strcmp(name, "*") == 0) {
		return Xml_children(x);
	}
	return Xml_child(x, name);
}

As3Xml *any_to_xml(Any v)
{
	if (v.tag == ANY_T_STR) {
		return Xml_parse(v.u.s);
	}
	if (v.tag != ANY_T_OBJ || v.u.p == NULL) {
		return NULL;
	}
	if (((const As3Object *)v.u.p)->klass == &As3Xml_class) {
		return v.u.p;
	}
	if (as3_is_list_class(((const As3Object *)v.u.p)->klass)) { /* an XMLList of one element */
		return Xml_first(v.u.p);
	}
	as3_warn("not XML where XML is wanted", any_className(v));
	return NULL;
}

/* the children of x called name: how many (*n), and the one at index at (NULL: there is none) */
static As3Xml *xml_find(const As3Xml *x, const char *name, uint32_t at, uint32_t *n)
{
	uint32_t count = x != NULL ? x->childList->length : 0, got = 0;
	As3Xml *found = NULL;
	if (name == NULL) { /* child(null): the name "null" */
		name = "null";
	}
	if (name[0] == '*' && name[1] == 0) { /* xml.* and child("*"): every element */
		*n = count;
		return at < count ? LIST_AT(x->childList, at).u.p : NULL;
	}
	if (name[0] >= '0' && name[0] <= '9') { /* child(2): the third one (no element's name begins with a digit; E4X 13.4.4.6) */
		char *end;
		unsigned long k = strtoul(name, &end, 10);
		*n = *end == 0 && k < count;
		return *n != 0 && at == 0 ? LIST_AT(x->childList, k).u.p : NULL;
	}
	for (uint32_t i = 0; i < count; i++) {
		As3Xml *c = LIST_AT(x->childList, i).u.p;
		if (c->name == name || (c->name[0] == name[0] && strcmp(c->name, name) == 0)) {
			if (got++ == at) {
				found = c;
			}
		}
	}
	*n = got;
	return found;
}

As3List *Xml_child(const As3Xml *x, const char *name)
{
	uint32_t n, put = 0;
	As3Xml *one = xml_find(x, name, 0, &n);
	if (n <= 1) {
		return n == 0 ? List_new() : List_of(1, (Any[]){any_obj(one)});
	}
	As3List *out = list_new_with(n);
	list_reserve_to(out, n, true);
	const char *of = name != NULL ? name : "null";
	bool all = of[0] == '*' && of[1] == 0;
	for (uint32_t i = 0; put < n; i++) {
		As3Xml *c = LIST_AT(x->childList, i).u.p;
		if (all || c->name == of || (c->name[0] == of[0] && strcmp(c->name, of) == 0)) {
			LIST_PUT(out, put, any_obj(c));
			put++;
		}
	}
	out->length = n;
	return out;
}

int32_t Xml_childCount(const As3Xml *x, const char *name)
{
	uint32_t n;
	xml_find(x, name, 0, &n);
	return (int32_t)n;
}

As3Xml *Xml_childAt(const As3Xml *x, const char *name, int32_t i)
{
	uint32_t n;
	return i < 0 ? NULL : xml_find(x, name, (uint32_t)i, &n);
}

static void xml_descend(const As3Xml *x, const char *name, As3List *out)
{
	for (uint32_t i = 0; x != NULL && i < x->childList->length; i++) {
		As3Xml *c = LIST_AT(x->childList, i).u.p;
		if (strcmp(c->name, name) == 0 || strcmp(name, "*") == 0) {
			List_push(out, any_obj(c));
		}
		xml_descend(c, name, out);
	}
}

As3List *Xml_descendants(const As3Xml *x, const char *name)
{
	As3List *out = List_new();
	xml_descend(x, name, out);
	return out;
}

As3List *Xml_attributes(const As3Xml *x)
{
	As3List *out = List_new();
	for (uint32_t i = 0; x != NULL && i < x->attrCount; i++) {
		/* XML nodes: Level Up! takes them with for each (var a:XML ...), and a string was parsed as markup then: "" (T_XmlIndex) */
		As3Xml *a = xml_new(x->attrNames[i]);
		a->text = x->attrValues[i];
		a->attribute = true;
		List_push(out, any_obj(a));
	}
	return out;
}

As3List *Xml_text(const As3Xml *x)
{
	As3List *out = List_new();
	if (x != NULL && x->text[0]) {
		List_push(out, any_str(x->text));
	}
	return out;
}

As3Xml *Xml_first(const As3List *list)
{
	if (list == NULL || list->length == 0 || LIST_AT(list, 0).tag != ANY_T_OBJ) {
		return NULL;
	}
	return LIST_AT(list, 0).u.p;
}

/* E4X ToString of a value that becomes text: null is "null" (never a NULL text, which the writer read) */
static const char *xml_value_text(Any v)
{
	const char *t = v.tag == ANY_T_NULL ? "null" : any_to_str(v);
	return t ? t : "";
}

Any Xml_setChild(As3Xml *x, const char *name, Any value)
{
	if (x == NULL || name == NULL) {
		return value;
	}
	if (name[0] == '@') {
		Xml_setAttr(x, name + 1, any_to_str(value));
		return value;
	}
	bool isXml = is_xml(value);
	/* an XMLList puts its elements there; any other value (an Array [1, 2], a number, null) is
	   converted to a String: <b>1,2</b>, <c>null</c>. An Array's items were taken for XML nodes
	   (audit AUD-002, AUD-036, T_AuditXml) */
	bool isList = value.tag == ANY_T_OBJ && value.u.p != NULL && as3_is_list_class(((As3Object *)value.u.p)->klass);
	for (uint32_t i = 0; isList && i < ((const As3List *)value.u.p)->length; i++)
		isList = is_xml(LIST_AT((const As3List *)value.u.p, i));
	/* the first child of that name keeps its place; the others go */
	int32_t at = -1;
	As3List *kept = List_new();
	for (uint32_t i = 0; i < x->childList->length; i++) {
		As3Xml *c = LIST_AT(x->childList, i).u.p;
		if (strcmp(c->name, name) == 0) {
			if (at < 0) {
				at = (int32_t)kept->length;
			}
			continue;
		}
		List_push(kept, LIST_AT(x->childList, i));
	}
	As3List *put = List_new();
	if (isXml) {
		List_push(put, value);
	} else if (isList) {
		const As3List *l = value.u.p;
		for (uint32_t i = 0; i < l->length; i++)
			List_push(put, LIST_AT(l, i));
	} else { /* text: an element of that name holding it */
		As3Xml *e = xml_new(name);
		e->text = xml_value_text(value);
		List_push(put, any_obj(e));
	}
	if (at < 0) {
		at = (int32_t)kept->length;
	}
	As3List *out = List_new();
	for (uint32_t i = 0; i < kept->length; i++) {
		if ((int32_t)i == at) {
			for (uint32_t j = 0; j < put->length; j++)
				List_push(out, LIST_AT(put, j));
		}
		List_push(out, LIST_AT(kept, i));
	}
	if (at == (int32_t)kept->length) {
		for (uint32_t j = 0; j < put->length; j++)
			List_push(out, LIST_AT(put, j));
	}
	for (uint32_t j = 0; j < out->length; j++)
		((As3Xml *)LIST_AT(out, j).u.p)->parentNode = AS3_WB(As3Xml *, x);
	x->childList = out;
	return value;
}

As3Xml *Xml_appendChild(As3Xml *x, Any child)
{
	if (x == NULL) {
		return x;
	}
	if (child.tag == ANY_T_OBJ && ((As3Object *)child.u.p)->klass == &As3Xml_class) {
		As3Xml *c = child.u.p;
		c->parentNode = AS3_WB(As3Xml *, x);
		xml_push(x, child);
	} else if (child.tag == ANY_T_OBJ && as3_is_list_class(((As3Object *)child.u.p)->klass)) {
		const As3List *l = child.u.p;
		for (uint32_t i = 0; i < l->length; i++)
			Xml_appendChild(x, LIST_AT(l, i));
	} else if (child.tag != ANY_T_UNDEF) { /* a String, number, Boolean or null: a text node (T_AuditXml) */
		x->text = AS3_CAT(x->text, xml_value_text(child));
	}
	return x;
}

/* new XML(v): an XML is copied, an XMLList of one item gives a copy of that item, anything else is
   read as text. as2c made it Xml_parse(String(v)): String() of an element without children is its text
   (""), so Snailiad's `new XML(<vars/>)` became an element without a name; the save data's <vars> was
   never found again, the snail came back at (0, 0) after dying, died, came back... (2026-11-23,
   T_XmlNew) */
As3Xml *Xml_new(Any v)
{
	if (v.tag == ANY_T_OBJ && v.u.p != NULL) {
		const As3Class *k = ((As3Object *)v.u.p)->klass;
		if (k == &As3Xml_class) {
			return Xml_copy(v.u.p);
		}
		if (as3_is_list_class(k)) {
			const As3List *l = v.u.p;
			if (l->length == 1 && LIST_AT(l, 0).tag == ANY_T_OBJ && LIST_AT(l, 0).u.p != NULL &&
				((As3Object *)LIST_AT(l, 0).u.p)->klass == &As3Xml_class) {
				return Xml_copy(LIST_AT(l, 0).u.p);
			}
		}
	}
	if (v.tag == ANY_T_UNDEF || v.tag == ANY_T_NULL) {
		return Xml_parse("");
	}
	return Xml_parse(any_to_str(v));
}

As3Xml *Xml_copy(const As3Xml *x)
{
	if (x == NULL) {
		return NULL;
	}
	As3Xml *c = xml_new(x->name);
	c->text = x->text;
	if (x->attrCount > 0) {
		xml_attrs(c, x->attrNames, x->attrValues, x->attrCount);
	}
	for (uint32_t i = 0; i < x->childList->length; i++) {
		As3Xml *k = Xml_copy(LIST_AT(x->childList, i).u.p);
		k->parentNode = c;
		xml_push(c, any_obj(k));
	}
	return c;
}

int32_t Xml_length(const As3Xml *x)
{
	return x ? 1 : 0;
}

int32_t Xml_childIndex(const As3Xml *x)
{
	if (x == NULL || x->parentNode == NULL) {
		return -1;
	}
	return List_indexOf(x->parentNode->childList, any_obj(x));
}

bool Xml_hasOwnProperty(const As3Xml *x, const char *name)
{
	if (x == NULL || name == NULL) {
		return false;
	}
	if (name[0] == '@') {
		for (uint32_t i = 0; i < x->attrCount; i++)
			if (strcmp(x->attrNames[i], name + 1) == 0) {
				return true;
			}
		return false;
	}
	return Xml_child(x, name)->length > 0;
}

static void xml_escape_into(StrBuf *out, const char *s, bool attr)
{
	const char *run = s;
	for (const char *p = s;; p++) {
		const char *rep = *p == '<' ? "&lt;" : *p == '>' ? "&gt;" : *p == '&' ? "&amp;" : (*p == '"' && attr) ? "&quot;" : NULL;
		if (rep != NULL || *p == 0) {
			sb_addn(out, run, (size_t)(p - run));
			if (rep != NULL) {
				sb_add(out, rep);
			}
			run = p + 1;
		}
		if (*p == 0) {
			break;
		}
	}
}

static const char *xml_escape(const char *s, bool attr)
{
	StrBuf out = {0};
	xml_escape_into(&out, s, attr);
	return sb_done(&out);
}

static void xml_write(StrBuf *s, const As3Xml *x, int depth)
{
	char indent[64];
	int n = depth * 2 < 62 ? depth * 2 : 62;
	memset(indent, ' ', (size_t)n);
	indent[n] = 0;
	sb_add(s, indent);
	sb_add(s, "<");
	sb_add(s, x->name);
	for (uint32_t i = 0; i < x->attrCount; i++) {
		const char *name = x->attrNames[i], *value = x->attrValues[i];
		size_t n = strlen(name), v = strcspn(value, "<>&\"");
		char piece[96];
		if (value[v] == 0 && n + v + 4 <= sizeof piece && (unsigned char)name[0] < 0x80 && (unsigned char)value[0] < 0x80) {
			/* most of them: one piece instead of six */
			piece[0] = ' ';
			memcpy(piece + 1, name, n);
			piece[n + 1] = '=', piece[n + 2] = '"';
			memcpy(piece + n + 3, value, v);
			piece[n + 3 + v] = '"';
			sb_addn(s, piece, n + v + 4);
			continue;
		}
		sb_add(s, " ");
		sb_add(s, name);
		sb_add(s, "=\"");
		xml_escape_into(s, value, true);
		sb_add(s, "\"");
	}
	if (x->childList->length == 0 && x->text[0] == 0) {
		sb_add(s, "/>");
		return;
	}
	sb_add(s, ">");
	xml_escape_into(s, x->text, false);
	for (uint32_t i = 0; i < x->childList->length; i++) {
		sb_add(s, "\n");
		xml_write(s, LIST_AT(x->childList, i).u.p, depth + 1);
	}
	if (x->childList->length) {
		sb_add(s, "\n");
		sb_add(s, indent);
	}
	sb_add(s, "</");
	sb_add(s, x->name);
	sb_add(s, ">");
}

static const char *xml_string(const As3Xml *x, int depth)
{
	if (x->attribute) {
		return x->text;
	}
	StrBuf s = {0};
	xml_write(&s, x, depth);
	return sb_done(&s);
}

const char *Xml_toXMLString(const As3Xml *x)
{
	return x ? xml_string(x, 0) : "";
}

const char *Xml_value(Any v, bool attr)
{
	if (!attr && v.tag == ANY_T_OBJ && v.u.p != NULL) {
		const As3Class *k = ((const As3Object *)v.u.p)->klass;
		if (k == &As3Xml_class) { /* an element: put in as markup */
			return Xml_toXMLString(v.u.p);
		}
		if (as3_is_list_class(k)) { /* an XMLList: each of its elements */
			const As3List *l = v.u.p;
			StrBuf out = {0};
			for (uint32_t i = 0; i < l->length; i++) {
				Any e = LIST_AT(l, i);
				if (e.tag == ANY_T_OBJ && e.u.p != NULL && ((const As3Object *)e.u.p)->klass == &As3Xml_class) {
					xml_write(&out, e.u.p, 0);
				} else {
					sb_add(&out, xml_escape(any_to_str(e), false));
				}
			}
			return sb_done(&out);
		}
	}
	const char *s = any_to_str(v);
	if (s == NULL) {
		s = v.tag == ANY_T_UNDEF ? "undefined" : "null";
	}
	s = xml_escape(s, attr);
	return attr ? AS3_CAT("\"", s, "\"") : s;
}

static const As3Xml *xml_item(const As3List *l, uint32_t i)
{
	Any v = LIST_AT(l, i);
	return v.tag == ANY_T_OBJ && ((As3Object *)v.u.p)->klass == &As3Xml_class ? v.u.p : NULL;
}

const char *XmlList_toXMLString(const As3List *l)
{
	StrBuf out = {0};
	for (uint32_t i = 0; l != NULL && i < l->length; i++) {
		const As3Xml *x = xml_item(l, i);
		if (x != NULL) {
			if (i != 0) {
				sb_add(&out, "\n");
			}
			xml_write(&out, x, 0);
		} else if (LIST_AT(l, i).tag == ANY_T_STR) { /* a text node (Xml_text) */
			if (i != 0) {
				sb_add(&out, "\n");
			}
			xml_escape_into(&out, LIST_AT(l, i).u.s, false);
		}
	}
	return sb_done(&out);
}

const char *XmlList_toString(const As3List *l)
{
	if (l != NULL && l->length == 1 && LIST_AT(l, 0).tag == ANY_T_STR) {
		return LIST_AT(l, 0).u.s; /* x.text() as a String was "" (2026-12-03, T_ArrayEqNum) */
	}
	if (l != NULL && l->length == 1 && xml_item(l, 0) != NULL) {
		return Xml_toString(xml_item(l, 0));
	}
	return XmlList_toXMLString(l);
}

const char *XmlList_attribute(const As3List *l, const char *name)
{
	StrBuf out = {0};
	for (uint32_t i = 0; l != NULL && i < l->length; i++) {
		const As3Xml *x = xml_item(l, i);
		if (x != NULL) {
			sb_add(&out, Xml_attr(x, name));
		}
	}
	return sb_done(&out);
}

As3List *XmlList_children(const As3List *l)
{
	As3List *out = List_new();
	for (uint32_t i = 0; l != NULL && i < l->length; i++) {
		const As3Xml *x = xml_item(l, i);
		As3List *c = x != NULL ? Xml_children(x) : NULL;
		for (uint32_t j = 0; c != NULL && j < c->length; j++)
			List_push(out, LIST_AT(c, j));
	}
	return out;
}

As3List *XmlList_child(const As3List *l, const char *name)
{
	As3List *out = List_new();
	for (uint32_t i = 0; l != NULL && i < l->length; i++) {
		const As3Xml *x = xml_item(l, i);
		As3List *c = x != NULL ? Xml_child(x, name) : NULL;
		for (uint32_t j = 0; c != NULL && j < c->length; j++)
			List_push(out, LIST_AT(c, j));
	}
	return out;
}

const char *Xml_toString(const As3Xml *x)
{
	if (x == NULL) {
		return "";
	}
	if (x->childList->length == 0) {
		return x->text; /* simple content: the text */
	}
	return xml_string(x, 0);
}

/* ---- ByteArray ----------------------------------------------------------------------------------------- */

const char *Embed_string(const char *embedName); /* flash/flash.h */

/* ---- reflection ------------------------------------------------------------------------------------------ */

static const As3ClassInfo *info_of(const As3Class *klass)
{
	/* small cache: the table is searched once per class */
	enum { SLOTS = 256 };
	static const As3Class *keys[SLOTS];
	static const As3ClassInfo *values[SLOTS];
	uint32_t h = (uint32_t)(((uintptr_t)klass >> 3) * 2654435761u) & (SLOTS - 1);
	for (uint32_t n = 0; n < SLOTS; n++, h = (h + 1) & (SLOTS - 1)) {
		if (keys[h] == klass) {
			return values[h];
		}
		if (keys[h] == NULL) {
			break;
		}
	}
	const As3ClassInfo *found = NULL;
	for (const As3ClassInfo *ci = As3_reflectTable; ci != NULL && ci->klass != NULL; ci++)
		if (ci->klass == klass) {
			found = ci;
			break;
		}
	/* the engine's own classes (flash/flash.c: BitmapData) */
	extern const As3ClassInfo *const As3_engineReflectTable;
	for (const As3ClassInfo *ci = As3_engineReflectTable; found == NULL && ci != NULL && ci->klass != NULL; ci++)
		if (ci->klass == klass) {
			found = ci;
		}
	if (keys[h] == NULL) {
		keys[h] = klass;
		values[h] = found;
	}
	return found;
}

/* the reflection entry of a class (bytes.c: AMF3 writes an object's public variables) */
const As3ClassInfo *as3_class_info(const As3Class *klass)
{
	return info_of(klass);
}

/* an object of a dynamic class: where its run-time properties are (As3Dict *_dyn), else NULL */
static As3Dict **dyn_slot(void *object, const As3Class *klass)
{
	for (const As3Class *k = klass; k != NULL; k = k->super) {
		const As3ClassInfo *ci = info_of(k);
		if (ci != NULL && ci->dynOffset != 0) {
			return (As3Dict **)((char *)object + ci->dynOffset);
		}
	}
	return NULL;
}

/* the run-time properties of an object of a dynamic class (create: make the dictionary), or NULL */
static As3Dict *listProps; /* the dynamic properties of Arrays, by the list (weak keys): dyn_props */

static As3Dict *dyn_props(void *object, const As3Class *klass, bool create)
{
	As3Dict **slot = dyn_slot(object, klass);
	if (slot == NULL && as3_is_list_class(klass)) {
		/* an Array is a dynamic class: a.foo = 3 is kept (it was lost with a warning: code scan KS-28) */
		if (listProps == NULL) {
			if (!create) {
				return NULL;
			}
			listProps = Dict_newWeak(true);
			as3_gc_add_root(&listProps, sizeof listProps);
		}
		Any v = Dict_get(listProps, any_obj(object));
		if (v.tag == ANY_T_OBJ) {
			return v.u.p;
		}
		if (!create) {
			return NULL;
		}
		As3Dict *d = Dict_new();
		Dict_set(listProps, any_obj(object), any_obj(d));
		return d;
	}
	if (slot == NULL) {
		return NULL;
	}
	if (*slot == NULL && create) {
		*slot = Dict_new();
	}
	return *slot;
}

/* can the code of class `scope` reach a member of class `owner` by name (Flash's namespaces)?
   A private member: only its own class. Protected and internal: taken as reachable (the code of a
   subclass or of the same package, nearly always). hasOwnProperty / in: public members only. */
static bool reachable(char access, const As3Class *owner, const As3Class *scope)
{
	if (access == 0 || scope == AS3_SCOPE_ALL) {
		return true;
	}
	if (scope == AS3_SCOPE_PUBLIC) {
		return false;
	}
	return access != 'p' || scope == owner;
}

/* the field called name of klass or of a superclass that the code of `scope` reaches: a private
   field of a subclass is passed over (the superclass's field of the same name is the one Flash finds) */
/* Lookups by name, remembered: a member read or call by name (dyn_get_in, dyn_callv_in: untyped code,
   `obj[name]`, Flixel's FlxG.keys["LEFT"]) searched every field of the class and of each superclass with
   strcmp, every time. Robot Wants Kitty spent more than half of its game time there (PC --profile,
   2026-11-21: dyn_get_in, find_field, strcmp, strncpy). The class tables never change, so a result (also
   "not there") stays true; the key is the name's TEXT (a name made at run time may be freed and its
   memory reused for another name). */
enum { FIND_SLOTS = 2048, FIND_NAME = 48 };
typedef struct {
	const As3Class *klass, *scope;
	uint8_t kind; /* 1 field, 2 static field, 3 method */
	char name[FIND_NAME];
	const void *result;
} FindCache;
static FindCache findCache[FIND_SLOTS];

static FindCache *find_slot(const As3Class *klass, const char *name, int kind, const As3Class *scope, bool *hit)
{
	uint32_t h = 2166136261u;
	for (const char *c = name; *c; c++)
		h = (h ^ (uint8_t)*c) * 16777619u;
	h ^= (uint32_t)((uintptr_t)klass >> 3) * 2654435761u ^ (uint32_t)((uintptr_t)scope >> 3) * 40503u ^ (uint32_t)kind;
	FindCache *e = &findCache[h & (FIND_SLOTS - 1)];
	*hit = e->kind == kind && e->klass == klass && e->scope == scope && strcmp(e->name, name) == 0;
	return e;
}

static void find_remember(FindCache *e, const As3Class *klass, const char *name, int kind, const As3Class *scope, const void *result)
{
	static bool skipped;
	if (!skipped) { /* class tables and names: no block (as3gc.c) */
		skipped = true;
		as3_gc_skip_root(findCache, sizeof findCache);
	}
	if (strlen(name) >= FIND_NAME) {
		return; /* a long name: not remembered */
	}
	e->klass = klass, e->scope = scope, e->kind = (uint8_t)kind, e->result = result;
	strcpy(e->name, name);
}

static const As3FieldInfo *find_field_slow(const As3Class *klass, const char *name, bool statics, const As3Class *scope);
static const As3MethodInfo *find_method_slow(const As3Class *klass, const char *name, const As3Class *scope);

static const As3FieldInfo *find_field(const As3Class *klass, const char *name, bool statics, const As3Class *scope)
{
	bool hit;
	int kind = statics ? 2 : 1;
	FindCache *e = find_slot(klass, name, kind, scope, &hit);
	if (hit) {
		return e->result;
	}
	const As3FieldInfo *f = find_field_slow(klass, name, statics, scope);
	find_remember(e, klass, name, kind, scope, f);
	return f;
}

static const As3MethodInfo *find_method(const As3Class *klass, const char *name, const As3Class *scope)
{
	bool hit;
	FindCache *e = find_slot(klass, name, 3, scope, &hit);
	if (hit) {
		return e->result;
	}
	const As3MethodInfo *m = find_method_slow(klass, name, scope);
	find_remember(e, klass, name, 3, scope, m);
	return m;
}

static const As3FieldInfo *find_field_slow(const As3Class *klass, const char *name, bool statics, const As3Class *scope)
{
	for (const As3Class *k = klass; k != NULL; k = k->super) {
		const As3ClassInfo *ci = info_of(k);
		for (uint32_t i = 0; ci != NULL && i < ci->fieldCount; i++)
			if ((ci->fields[i].address != NULL) == statics && strcmp(ci->fields[i].name, name) == 0 &&
				reachable(ci->fields[i].access, k, scope)) {
				return &ci->fields[i];
			}
	}
	return NULL;
}

/* lib_native/NativeReflect.as: the public instance variables of the object's class, the parents' first.
   for...in lists only dynamic properties; Flash's SharedObject (AMF) also stores these, so a save
   object of a class of the game (LevelUp's SavData) was written empty (audit AUD-041, T_AuditSave) */
Any NativeReflect_publicVars(Any object)
{
	As3List *out = List_new();
	if (object.tag != ANY_T_OBJ || object.u.p == NULL) {
		return any_obj(out);
	}
	const As3Class *chain[64];
	int n = 0;
	for (const As3Class *k = ((As3Object *)object.u.p)->klass; k != NULL && n < 64; k = k->super)
		chain[n++] = k;
	while (n-- > 0) {
		const As3ClassInfo *ci = info_of(chain[n]);
		for (uint32_t i = 0; ci != NULL && i < ci->fieldCount; i++)
			if (ci->fields[i].address == NULL && ci->fields[i].access == 0) {
				List_push(out, any_str(ci->fields[i].name));
			}
	}
	return any_obj(out);
}

static const As3MethodInfo *find_method_slow(const As3Class *klass, const char *name, const As3Class *scope)
{
	for (const As3Class *k = klass; k != NULL; k = k->super) {
		const As3ClassInfo *ci = info_of(k);
		for (uint32_t i = 0; ci != NULL && i < ci->methodCount; i++)
			if (strcmp(ci->methods[i].name, name) == 0 && reachable(ci->methods[i].access, k, scope)) {
				return &ci->methods[i];
			}
	}
	return NULL;
}

static Any field_read(const As3FieldInfo *f, void *base)
{
	void *p = f->address ? f->address : (char *)base + f->offset;
	switch (f->type) {
	case 'i': return any_num(*(int32_t *)p);
	case 'u': return any_num(*(uint32_t *)p);
	case 'n': return any_num(*(Number *)p);
	case 'b': return any_bool(*(bool *)p);
	case 's': return any_str(*(const char **)p);
	case 'o': return any_obj(*(void **)p);
	case 'a': return *(Any *)p;
	case 'F': return as3_callback_value(((void **)p)[0], ((void **)p)[1]);
	case 'I': case 'U': return any_obj(List_ofInts(*(const int32_t **)p, *(uint32_t *)((char *)base + f->size), f->type == 'U'));
	case 'C': return any_obj(List_ofPointers(*(void *const **)p, *(uint32_t *)((char *)base + f->size)));
	case 'A': return any_obj(List_fromArray(p)); /* an engine array in place (FlxGroup.members) */
	case 'B': return *(void **)p ? any_obj(List_fromArray(*(void **)p)) : ANY_NULL;
	case 'p': return any_point(*(void **)p);
	case 'q': return any_rect(*(void **)p);
	case 'r': return any_raw(*(void **)p);
	/* a struct stored in place: its address is the value */
	case 'P': return any_point(p);
	case 'R': return any_rect(p);
	case 'v': return any_raw(p);
	default: return ANY_UNDEF;
	}
}

static void field_write(const As3FieldInfo *f, void *base, Any v)
{
	void *p = f->address ? f->address : (char *)base + f->offset;
	switch (f->type) {
	case 'i': *(int32_t *)p = AS3_INT(any_to_num(v)); break;
	case 'u': *(uint32_t *)p = AS3_UINT(any_to_num(v)); break;
	case 'n': *(Number *)p = any_to_num(v); break;
	case 'b': *(bool *)p = any_to_bool(v); break;
	/* the write barrier (as3.h): a field of an object (a static is a global: scanned again at the end) */
	case 's': AS3_STORE_WB(const char *, *(const char **)p, any_coerce_str(v)); break;
	case 'o': case 'p': case 'q': case 'r': AS3_STORE_WB(void *, *(void **)p, any_to_obj(v)); break;
	case 'F': {
		As3CallbackRaw cb = as3_to_callback(v, 2); /* the kind only chooses the trampoline: see field_read */
		AS3_STORE_WB(void *, ((void **)p)[0], cb.self);
		((void **)p)[1] = cb.fn;
		break;
	}
	case 'a': AS3_STORE_WB_ANY(*(Any *)p, v); break;
	case 'v': case 'P': case 'R':
		if (any_to_obj(v) != NULL) {
			memcpy(p, any_to_obj(v), f->size);
		}
		break;
	}
}

static const As3Class *class_of(Any object, bool *isClass)
{
	*isClass = object.tag == ANY_T_CLASS;
	if (object.tag == ANY_T_CLASS) {
		/* a static member by name: the class's statics must be set first (Anodyne's dialogue,
		   NPC_Data_EN[name] read through describeType, was undefined: the class was never used before) */
		const As3ClassInfo *ci = info_of(object.u.p);
		if (ci != NULL && ci->staticInit != NULL) {
			ci->staticInit();
		}
		return object.u.p;
	}
	if (object.tag == ANY_T_OBJ) {
		return ((As3Object *)object.u.p)->klass;
	}
	return NULL;
}

static void missing(const char *what, Any object, const char *name)
{
	as3_warn(what, AS3_CAT(object.tag == ANY_T_UNDEF ? "undefined" : any_className(object), ".", name));
	/* Flash: a member of null or undefined (read, write or call) is TypeError #1009 (the event dispatch
	   catches it, as Flash Player does); other misses stay warnings (a member the engine lacks) */
	if (strstr(what, "on null/undefined") != NULL) {
		as3_null_error();
	}
}

/* ---- class objects and prototypes ----------------------------------------------------------
   AVM2: a class object is a dynamic object (Math.NaN = Number.NaN adds a property to it), and every
   class has a prototype object: a property an object's class does not declare is looked for there
   (Array.prototype.copy = function () {...}; then [1, 2].copy(), `this` the array). Made the first
   time a program uses them; a program that never does pays nothing. */
typedef struct ClassExtra {
	const As3Class *klass;
	As3Dict *props; /* the class object's own dynamic properties */
	As3Dict *proto; /* its prototype object */
} ClassExtra;
#define MAX_CLASS_EXTRA 128
static ClassExtra classExtra[MAX_CLASS_EXTRA];
static int classExtraCount;

static void builtin_proto_fill(const As3Class *k, As3Dict *proto);

static ClassExtra *class_extra(const As3Class *k, bool create)
{
	for (int i = 0; i < classExtraCount; i++)
		if (classExtra[i].klass == k) {
			return &classExtra[i];
		}
	if (!create || classExtraCount == MAX_CLASS_EXTRA) {
		return NULL;
	}
	if (classExtraCount == 0) {
		as3_gc_add_root(classExtra, sizeof classExtra);
	}
	ClassExtra *e = &classExtra[classExtraCount++];
	e->klass = k;
	e->props = Dict_new();
	e->proto = Dict_new();
	builtin_proto_fill(k, e->proto);
	return e;
}

const As3Class *as3_builtin_class(const char *name)
{
	extern const As3Class As3Bytes_class;
	if (strcmp(name, "Array") == 0) {
		return &As3List_class;
	}
	if (strcmp(name, "Object") == 0) {
		return &As3Dict_class;
	}
	if (strcmp(name, "Function") == 0) {
		return &As3Closure_class;
	}
	if (strcmp(name, "XML") == 0) {
		return &As3Xml_class;
	}
	if (strcmp(name, "ByteArray") == 0) {
		return &As3Bytes_class;
	}
	for (int i = 0; i < builtinMadeCount; i++)
		if (strcmp(builtinMade[i].name, name) == 0) {
			return &builtinMade[i];
		}
	if (builtinMadeCount == 32) {
		return NULL;
	}
	builtinMade[builtinMadeCount].name = name;
	return &builtinMade[builtinMadeCount++];
}

/* a class object of as3_builtin_class (String, int, Object, Array...): a Class value, not a file path
   (any_classref; code scan KS-07: `var c:Class = String; trace(c)` printed the struct's bytes) */
static bool is_builtin_class(const void *k)
{
	extern const As3Class As3Bytes_class;
	if (k == &As3List_class || k == &As3Dict_class || k == &As3Closure_class || k == &As3Xml_class || k == &As3Bytes_class) {
		return true;
	}
	return (const As3Class *)k >= builtinMade && (const As3Class *)k < builtinMade + builtinMadeCount;
}

/* the built-in methods on the prototypes of String and Array (String.prototype.charCodeAt read as a
   value, then called with .call(s, i)): a function that calls the built-in method on its `this` */
static const char *const STRING_METHODS[] = {"charAt", "charCodeAt", "indexOf", "lastIndexOf", "split", "substr", "substring",
	"slice", "toLowerCase", "toUpperCase", "replace", "toString", "valueOf", NULL};
static const char *const ARRAY_METHODS[] = {"push", "pop", "shift", "unshift", "indexOf", "lastIndexOf", "join", "splice", "slice",
	"concat", "reverse", "toString", NULL};
static int protoBypass; /* the next dyn_callv calls the built-in method, not a prototype's */

static Any builtin_method_thunk(void *self, int argc, const Any *argv)
{
	Any t = as3_take_this();
	protoBypass = 1;
	return dyn_callv_in(AS3_SCOPE_ALL, t, (const char *)self, argc, argv);
}

static void builtin_proto_fill(const As3Class *k, As3Dict *proto)
{
	const char *const *names = k == &As3List_class ? ARRAY_METHODS : k == as3_builtin_class("String") ? STRING_METHODS : NULL;
	for (int i = 0; names != NULL && names[i] != NULL; i++)
		Dict_sets(proto, names[i], any_fn3(names[i], (void *)builtin_method_thunk, builtin_method_thunk));
}

/* a prototype's property for an object of class k (its class's, then its superclasses'), not one of
   the built-in methods above (those are the class's own methods, called directly) */
static bool proto_find(const As3Class *k, const char *name, Any *out)
{
	if (classExtraCount == 0) {
		return false;
	}
	for (; k != NULL; k = k->super) {
		ClassExtra *e = class_extra(k, false);
		if (e == NULL || !Dict_has(e->proto, name)) {
			continue;
		}
		Any v = Dict_gets(e->proto, name);
		if (v.tag == ANY_T_OBJ && v.u.p != NULL && ((As3Object *)v.u.p)->klass == &As3Closure_class &&
			((As3Closure *)v.u.p)->thunk == builtin_method_thunk) {
			return false;
		}
		*out = v;
		return true;
	}
	return false;
}

/* Point / Rectangle members: the structs are plain Numbers in the order x, y, width, height */
static Number *struct_member(Any object, const char *name)
{
	static const char *const names[] = {"x", "y", "width", "height"};
	int count = object.tag == ANY_T_POINT ? 2 : object.tag == ANY_T_RECT ? 4 : 0;
	for (int i = 0; i < count; i++)
		if (strcmp(name, names[i]) == 0) {
			return (Number *)object.u.p + i;
		}
	return NULL;
}

/* left, top, right, bottom of a Rectangle held as an Object: 0..3, else -1 (T_PushRect) */
static int rect_edge(Any object, const char *name)
{
	static const char *const names[] = {"left", "top", "right", "bottom"};
	for (int i = 0; object.tag == ANY_T_RECT && i < 4; i++)
		if (strcmp(name, names[i]) == 0) {
			return i;
		}
	return -1;
}

Any dyn_get(Any object, const char *name)
{
	return dyn_get_in(AS3_SCOPE_ALL, object, name);
}

Any dyn_get_in(const As3Class *scope, Any object, const char *name)
{
	bool isClass;
	if (object.tag == ANY_T_POINT || object.tag == ANY_T_RECT || object.tag == ANY_T_RAW) {
		Number *m = struct_member(object, name);
		int edge = m == NULL ? rect_edge(object, name) : -1;
		if (edge >= 0) {
			const Number *r = object.u.p;
			return any_num(edge < 2 ? r[edge] : r[edge - 2] + r[edge]);
		}
		if (m == NULL) {
			as3_warn("no such member (read) on an engine struct", name);
		}
		return m ? any_num(*m) : ANY_UNDEF;
	}
	const As3Class *k = class_of(object, &isClass);
	if (k == NULL) {
		if (object.tag == ANY_T_STR && strcmp(name, "length") == 0) {
			return any_num(as3_strlen(object.u.s));
		}
		missing("member read on null/undefined", object, name);
		return ANY_UNDEF;
	}
	if (!isClass) {
		if (k == &As3Dict_class) {
			return Dict_gets(object.u.p, name);
		}
		if (as3_is_list_class(k)) {
			As3List *l = object.u.p;
			if (strcmp(name, "length") == 0) {
				return any_num(l->length);
			}
			/* an XMLList (a list of XML elements): list.name = the children called name of every element */
			bool xml = l->length > 0;
			for (uint32_t i = 0; xml && i < l->length; i++)
				xml = LIST_AT(l, i).tag == ANY_T_OBJ && LIST_AT(l, i).u.p != NULL && ((const As3Object *)LIST_AT(l, i).u.p)->klass == &As3Xml_class;
			if (xml) {
				As3List *out = List_new();
				for (uint32_t i = 0; i < l->length; i++) {
					As3List *c = Xml_child(LIST_AT(l, i).u.p, name);
					for (uint32_t j = 0; j < c->length; j++)
						List_push(out, LIST_AT(c, j));
				}
				return any_obj(out);
			}
			/* an Array's own dynamic property (a.foo = 3: code scan KS-28) */
			As3Dict *props = dyn_props(l, k, false);
			return props != NULL ? Dict_gets(props, name) : ANY_UNDEF;
		}
		if (k == &As3Closure_class && strcmp(name, "length") == 0) {
			return any_num(closure_length(object.u.p));
		}
		if (k == &As3Xml_class) {
			return any_obj(Xml_child(object.u.p, name));
		}
		if (as3_is_bytes_class(k)) {
			/* an untyped ByteArray (Snailiad's save code reads data.length through `*`: "no such member
			   (read): ByteArray.length" and the game stopped, 2026-11-21) */
			As3Bytes *b = object.u.p;
			char *end = NULL;
			long index = strtol(name, &end, 10);
			if (end != name && *end == '\0') {
				return any_num(As3Bytes_get(b, (int32_t)index));
			}
			if (strcmp(name, "length") == 0) {
				return any_num(b->length);
			}
			if (strcmp(name, "position") == 0) {
				return any_num(b->position);
			}
			if (strcmp(name, "bytesAvailable") == 0) {
				return any_num(As3Bytes_get_bytesAvailable(b));
			}
			if (strcmp(name, "endian") == 0) {
				return any_str(b->endian != NULL ? b->endian : "bigEndian");
			}
			if (strcmp(name, "objectEncoding") == 0) {
				return any_num(b->objectEncoding);
			}
		}
		{
			/* flash.display.Bitmap (flash/flash.h): {class, BitmapData *bitmapData} */
			extern const As3Class NativeBitmap_class;
			if (k == &NativeBitmap_class && strcmp(name, "bitmapData") == 0) {
				return any_raw(((void **)object.u.p)[1]);
			}
		}
	}
	const As3FieldInfo *f = find_field(k, name, isClass, scope);
	if (f == NULL && !isClass) {
		f = find_field(k, name, true, scope); /* a static read through an instance (constants) */
	}
	if (f != NULL) {
		return field_read(f, object.u.p);
	}
	const As3MethodInfo *m = find_method(k, name, scope);
	if (m != NULL) {
		if (strncmp(name, "get_", 4) != 0) {
			/* a property with a getter is listed as method "get_name" */
		}
		return any_fn3(isClass ? NULL : object.u.p, m->fn, m->thunk);
	}
	char accessor[96];
	snprintf(accessor, sizeof accessor, "get_%s", name); /* not a new string each read */
	const As3MethodInfo *g = find_method(k, accessor, scope);
	if (g != NULL && g->thunk != NULL) {
		return g->thunk(isClass ? NULL : object.u.p, 0, NULL);
	}
	if (isClass) {
		if (strcmp(name, "prototype") == 0) {
			return any_obj(class_extra(k, true)->proto);
		}
		ClassExtra *e = class_extra(k, false);
		if (e != NULL && Dict_has(e->props, name)) {
			return Dict_gets(e->props, name);
		}
	} else {
		Any v;
		if (proto_find(k, name, &v)) {
			return v;
		}
		if (strcmp(name, "constructor") == 0 && (dyn_slot(object.u.p, k) == NULL || dyn_props(object.u.p, k, false) == NULL ||
				!Dict_has(dyn_props(object.u.p, k, false), name))) {
			return any_class(k); /* Object.prototype's: the class of the object */
		}
	}
	if (!isClass && (dyn_slot(object.u.p, k) != NULL || as3_is_list_class(k))) {
		/* a dynamic class (an Array too): a property it never got reads as undefined (no error) */
		As3Dict *props = dyn_props(object.u.p, k, false);
		return props != NULL ? Dict_gets(props, name) : ANY_UNDEF;
	}
	missing("no such member (read)", object, name);
	return ANY_UNDEF;
}

Any dyn_set(Any object, const char *name, Any value)
{
	return dyn_set_in(AS3_SCOPE_ALL, object, name, value);
}

Any dyn_set_in(const As3Class *scope, Any object, const char *name, Any value)
{
	bool isClass;
	if (object.tag == ANY_T_POINT || object.tag == ANY_T_RECT || object.tag == ANY_T_RAW) {
		Number *m = struct_member(object, name);
		if (m != NULL) {
			*m = any_to_num(value);
		} else if (rect_edge(object, name) >= 0) {
			int edge = rect_edge(object, name);
			Number *r = object.u.p, v = any_to_num(value);
			if (edge < 2) { /* the other side stays where it is */
				r[edge + 2] += r[edge] - v;
				r[edge] = v;
			} else {
				r[edge] = v - r[edge - 2];
			}
		} else {
			as3_warn("no such member (write) on an engine struct", name);
		}
		return value;
	}
	const As3Class *k = class_of(object, &isClass);
	if (k == NULL) {
		missing("member write on null/undefined", object, name);
		return value;
	}
	if (!isClass && k == &As3Dict_class) {
		return Dict_sets(object.u.p, name, value);
	}
	if (!isClass && as3_is_bytes_class(k)) {
		As3Bytes *b = object.u.p;
		char *end = NULL;
		long index = strtol(name, &end, 10);
		if (end != name && *end == '\0') {
			As3Bytes_set(b, (int32_t)index, AS3_INT(any_to_num(value)));
			return value;
		}
		if (strcmp(name, "length") == 0) {
			As3Bytes_set_length(b, (uint32_t)any_to_num(value));
			return value;
		}
		if (strcmp(name, "position") == 0) {
			b->position = (uint32_t)any_to_num(value);
			return value;
		}
		if (strcmp(name, "endian") == 0) {
			b->endian = AS3_WB(const char *, any_to_str(value));
			return value;
		}
		if (strcmp(name, "objectEncoding") == 0) {
			b->objectEncoding = (uint32_t)any_to_num(value);
			return value;
		}
	}
	const As3FieldInfo *f = find_field(k, name, isClass, scope);
	if (f != NULL) {
		field_write(f, object.u.p, value);
		return value;
	}
	char accessor[96];
	snprintf(accessor, sizeof accessor, "set_%s", name);
	const As3MethodInfo *s = find_method(k, accessor, scope);
	if (s != NULL && s->thunk != NULL) {
		s->thunk(isClass ? NULL : object.u.p, 1, &value);
		return value;
	}
	if (!isClass) {
		As3Dict *props = dyn_props(object.u.p, k, true);
		if (props != NULL) {
			return Dict_sets(props, name, value);
		}
	} else {
		return Dict_sets(class_extra(k, true)->props, name, value); /* a class object is dynamic */
	}
	missing("no such member (write)", object, name);
	return value;
}

Any dyn_callv(Any object, const char *name, int argc, const Any *argv)
{
	return dyn_callv_in(AS3_SCOPE_ALL, object, name, argc, argv);
}

/* a class whose instances dyn_get_in / dyn_callv_in treat by their own rules before the class tables */
static bool plain_instance(const As3Class *k)
{
	extern const As3Class NativeBitmap_class;
	return k != NULL && k != &As3Dict_class && !as3_is_list_class(k) && k != &As3Xml_class && k != &As3Closure_class &&
		!as3_is_bytes_class(k) && k != &NativeBitmap_class;
}

/* as3rt.h As3DynSite.at: the place of `name` in a plain Object's keys, -1 if it has no such key */
static int32_t dict_site_find(As3DynSite *site, const As3Dict *d, const char *name)
{
	uint32_t i = site->at;
	if (i < d->length && d->keys[i] != NULL && (d->keys[i] == name || strcmp(d->keys[i], name) == 0)) {
		return (int32_t)i;
	}
	int32_t j = dict_find(d, name);
	if (j >= 0) {
		site->at = (uint32_t)j;
	}
	return j;
}

/* A place of the program that sees several classes in turn (the objects of a Flixel state: 8 particles, their emitter,
   an enemy, 8 particles..): what it found for the classes before the last one. The key is the place and the class, so
   no name is compared. Before, every change of class was a search in findCache by the name's text: a quarter of Robot
   Wants Kitty's frame in Azahar (2026-12-03). A place always has one name, one scope and one kind (field or method). */
enum { SITE_WAYS = 512 };
static struct { const As3DynSite *site; const As3Class *klass; const void *hit; } siteWays[SITE_WAYS];
static inline uint32_t site_way(const As3DynSite *site, const As3Class *k)
{
	uint32_t h = (uint32_t)((uintptr_t)site >> 2) * 2654435761u ^ (uint32_t)((uintptr_t)k >> 2) * 40503u;
	return (h ^ h >> 15) & (SITE_WAYS - 1);
}
/* the site's hit for k, put into the site; false: not known */
static inline bool site_recall(As3DynSite *site, const As3Class *k)
{
	uint32_t w = site_way(site, k);
	if (siteWays[w].site != site || siteWays[w].klass != k || k == NULL) {
		return false;
	}
	site->klass = k, site->hit = siteWays[w].hit;
	return true;
}
static void site_learn(As3DynSite *site, const As3Class *k, const void *hit)
{
	static bool skipped;
	if (!skipped) { /* class tables and places of the program: no block (as3gc.c) */
		skipped = true;
		as3_gc_skip_root(siteWays, sizeof siteWays);
	}
	uint32_t w = site_way(site, k);
	siteWays[w].site = site, siteWays[w].klass = k, siteWays[w].hit = hit;
	site->klass = k, site->hit = hit;
}

Any dyn_get_site_slow(As3DynSite *site, const As3Class *scope, Any object, const char *name)
{
	if (object.tag == ANY_T_OBJ && object.u.p != NULL) {
		const As3Class *k = ((As3Object *)object.u.p)->klass;
		if (k == &As3Dict_class) { /* dyn_get_in: Dict_gets */
			int32_t i = dict_site_find(site, object.u.p, name);
			return i < 0 ? ANY_UNDEF : ((const As3Dict *)object.u.p)->values[i];
		}
		if ((k == site->klass && k != NULL) || site_recall(site, k)) {
			return field_read(site->hit, object.u.p);
		}
		if (plain_instance(k)) {
			const As3FieldInfo *f = find_field(k, name, false, scope);
			if (f != NULL) {
				site_learn(site, k, f);
				return field_read(f, object.u.p);
			}
		}
	}
	return dyn_get_in(scope, object, name);
}

uint32_t List_seek_site(As3DynSite *site, const As3Class *scope, const As3List *l, uint32_t i, uint32_t n, const char *name, const char *key)
{
	if (l == NULL || key == NULL || l->compact) {
		return i;
	}
	uint32_t end = n < l->length ? n : l->length;
	/* a key that is a short number ("187"): its shared string. Two different shared number strings are different
	   numbers: an item whose name is one is not read at all */
	const char *shared = small_num_of(key) >= 0 ? key : split_small_number(key, strnlen(key, 5));
	const As3Class *klass = NULL; /* the last item's class, its field a plain String one at `offset` */
	size_t offset = 0;
	const AnyBox *items = l->items;
	for (; i < end; i++) {
		uint64_t v = items[i].v;
		if ((uint32_t)(v >> 47) != ANY_T_OBJ) {
			return i;
		}
		const As3Object *o = (const As3Object *)(uintptr_t)(v & ANYBOX_PTR);
		if (o->klass != klass || klass == NULL) {
			if (o->klass != site->klass || site->klass == NULL) {
				const As3FieldInfo *f = plain_instance(o->klass) ? find_field(o->klass, name, false, scope) : NULL;
				if (f == NULL) {
					return i;
				}
				site->klass = o->klass, site->hit = f;
			}
			const As3FieldInfo *f = (const As3FieldInfo *)site->hit;
			if (f->address != NULL || f->type != 's') {
				return i;
			}
			klass = o->klass, offset = f->offset;
		}
		const char *s = *(const char *const *)((const char *)o + offset);
		if (s == key || s == shared) {
			return i; /* (a null name is never the key) */
		}
		if (s == NULL || (shared != NULL && (uintptr_t)s - (uintptr_t)smallNum[0] < sizeof smallNum)) {
			continue;
		}
		if (s[0] == key[0] && strcmp(s, key) == 0) {
			return i;
		}
	}
	return i;
}

Any dyn_set_site(As3DynSite *site, const As3Class *scope, Any object, const char *name, Any value)
{
	if (object.tag == ANY_T_OBJ && object.u.p != NULL && ((As3Object *)object.u.p)->klass == &As3Dict_class) {
		As3Dict *d = object.u.p; /* dyn_set_in: Dict_sets */
		int32_t i = dict_site_find(site, d, name);
		if (i >= 0) {
			AS3_STORE_WB_ANY(d->values[i], value);
			return value;
		}
		return Dict_sets(d, name, value);
	}
	return dyn_set_in(scope, object, name, value);
}

Any dyn_callv_site(As3DynSite *site, const As3Class *scope, Any object, const char *name, int argc, const Any *argv)
{
	if (object.tag == ANY_T_OBJ && object.u.p != NULL) {
		const As3Class *k = ((As3Object *)object.u.p)->klass;
		if ((k == site->klass && k != NULL) || site_recall(site, k)) {
			protoBypass = 0;
			return ((const As3MethodInfo *)site->hit)->thunk(object.u.p, argc, argv);
		}
		if (plain_instance(k)) {
			const As3MethodInfo *m = find_method(k, name, scope);
			if (m != NULL && m->thunk != NULL) {
				site_learn(site, k, m);
				protoBypass = 0;
				return m->thunk(object.u.p, argc, argv);
			}
		}
	}
	return dyn_callv_in(scope, object, name, argc, argv);
}

/* forEach ('o'), filter ('i'), map ('m'), some ('s'), every ('e'): callback(item, index, array), `this` in it is thisObject */
static Any list_each(As3List *l, char kind, Any callback, Any thisObject)
{
	As3List *out = kind == 'm' || kind == 'i' ? List_new() : NULL;
	uint32_t n = l->length;
	for (uint32_t i = 0; i < n; i++) {
		Any item = List_get(l, (int32_t)i);
		Any args[3] = {item, any_num(i), any_obj(l)};
		Any r = callv_this(callback, thisObject, 3, args);
		if (kind == 'm') {
			List_push(out, r);
		} else if (kind == 'i') {
			if (any_to_bool(r)) {
				List_push(out, item);
			}
		} else if (kind == 's' ? any_to_bool(r) : kind == 'e' && !any_to_bool(r)) {
			return any_bool(kind == 's');
		}
	}
	return out != NULL ? any_obj(out) : kind == 'o' ? ANY_UNDEF : any_bool(kind == 'e');
}

Any dyn_callv_in(const As3Class *scope, Any object, const char *name, int argc, const Any *argv)
{
	bool isClass;
	if ((object.tag == ANY_T_POINT || object.tag == ANY_T_RECT) && argc == 0 && strcmp(name, "toString") == 0) {
		return any_str(any_to_str(object)); /* o.toString() of a Point / Rectangle held as an Object (KS-03) */
	}
	if (object.tag == ANY_T_POINT || object.tag == ANY_T_RECT || object.tag == ANY_T_RAW) {
		as3_warn("method call by name on an engine struct (not supported)", name);
		return ANY_UNDEF;
	}
	bool useProto = protoBypass == 0;
	protoBypass = 0;
	if (object.tag == ANY_T_STR) {
		/* String methods on an untyped value (a method the program put on String.prototype first) */
		Any pf;
		if (useProto && proto_find(as3_builtin_class("String"), name, &pf)) {
			return callv_this(pf, object, argc, argv);
		}
		const char *s = object.u.s;
		Any a0 = argc > 0 ? argv[0] : ANY_UNDEF;
		int32_t i0 = argc > 0 ? AS3_INT(any_to_num(argv[0])) : 0;
		int32_t i1 = argc > 1 ? AS3_INT(any_to_num(argv[1])) : 0x7fffffff;
		if (strcmp(name, "toString") == 0 || strcmp(name, "toXMLString") == 0 || strcmp(name, "valueOf") == 0) { return object; }
		if (strcmp(name, "indexOf") == 0) { return any_num(as3_str_indexOf(s, any_to_str(a0), argc > 1 ? i1 : 0)); }
		if (strcmp(name, "lastIndexOf") == 0) { return any_num(as3_str_lastIndexOf(s, any_to_str(a0), i1)); }
		if (strcmp(name, "split") == 0) { /* no separator (undefined): the whole String */
			return any_obj(argc == 0 || a0.tag == ANY_T_UNDEF ? as3_str_split1(s) : as3_str_split(s, any_to_str(a0), i1));
		}
		if (strcmp(name, "charAt") == 0) { return any_str(as3_str_charAt(s, i0)); }
		if (strcmp(name, "charCodeAt") == 0) { return any_num(as3_str_charCodeAt(s, i0)); }
		if (strcmp(name, "substr") == 0) { return any_str(as3_str_substr(s, i0, i1)); }
		if (strcmp(name, "substring") == 0) { return any_str(as3_str_substring(s, i0, i1)); }
		if (strcmp(name, "slice") == 0) { return any_str(as3_str_slice(s, i0, i1)); }
		if (strcmp(name, "toLowerCase") == 0) { return any_str(as3_str_toLowerCase(s)); }
		if (strcmp(name, "toUpperCase") == 0) { return any_str(as3_str_toUpperCase(s)); }
		/* the locale forms: Flash uses the system locale, the console has none; the plain mapping
		   (Level Up!'s HUD calls toLocaleUpperCase on an untyped value) */
		if (strcmp(name, "toLocaleLowerCase") == 0) { return any_str(as3_str_toLowerCase(s)); }
		if (strcmp(name, "toLocaleUpperCase") == 0) { return any_str(as3_str_toUpperCase(s)); }
		if (strcmp(name, "replace") == 0 && argc > 1) { return any_str(as3_str_replace(s, argv[0], argv[1])); }
		as3_warn("no such String method", name);
		return ANY_UNDEF;
	}
	if (object.tag == ANY_T_NUM && strcmp(name, "toString") == 0) {
		return any_str(as3_num_toString(object.u.n, argc > 0 ? AS3_INT(any_to_num(argv[0])) : 10));
	}
	const As3Class *k = class_of(object, &isClass);
	if (k == NULL) {
		missing("method call on null/undefined", object, name);
		return ANY_UNDEF;
	}
	if (!isClass && as3_is_bytes_class(k)) {
		bool handled = false;
		Any r = As3Bytes_dyncall(object.u.p, name, argc, argv, &handled);
		if (handled) {
			return r;
		}
	}
	if (!isClass) {
		if (k == &As3Dict_class) {
			As3Dict *d = object.u.p;
			if (!Dict_has(d, name)) {
				/* Object.prototype's methods */
				if (strcmp(name, "hasOwnProperty") == 0 || strcmp(name, "propertyIsEnumerable") == 0) {
					return any_bool(argc > 0 && Dict_has(d, any_to_str(argv[0]) ? any_to_str(argv[0]) : "null"));
				}
				if (strcmp(name, "setPropertyIsEnumerable") == 0) {
					return ANY_UNDEF; /* for..in here never lists a prototype's properties */
				}
				if (strcmp(name, "isPrototypeOf") == 0) {
					return any_bool(false);
				}
				if (strcmp(name, "valueOf") == 0) {
					return object;
				}
				if (strcmp(name, "toString") == 0 || strcmp(name, "toLocaleString") == 0) {
					return any_str("[object Object]");
				}
			}
			return callv_this(Dict_gets(d, name), object, argc, argv);
		}
		if (as3_is_list_class(k)) {
			As3List *l = object.u.p;
			Any pf;
			if (useProto && proto_find(&As3List_class, name, &pf)) {
				return callv_this(pf, object, argc, argv);
			}
			if (strcmp(name, "push") == 0) {
				for (int i = 0; i < argc; i++)
					List_push(l, argv[i]);
				return any_num(l->length);
			}
			if (strcmp(name, "pop") == 0) { return List_pop(l); }
			if (strcmp(name, "shift") == 0) { return List_shift(l); }
			if (strcmp(name, "indexOf") == 0 && argc > 0) { return any_num(argc > 1 ? List_indexOfFrom(l, argv[0], any_to_num(argv[1])) : List_indexOf(l, argv[0])); }
			if (strcmp(name, "join") == 0) { return any_str(List_join(l, argc > 0 && argv[0].tag != ANY_T_UNDEF ? (argv[0].tag == ANY_T_NULL ? "null" : any_to_str(argv[0])) : ",")); }
			if (strcmp(name, "splice") == 0 && argc > 1) {
				return any_obj(List_splice(l, AS3_INT(any_to_num(argv[0])), AS3_INT(any_to_num(argv[1])), argc > 2 ? List_of((uint32_t)argc - 2, argv + 2) : NULL));
			}
			if (strcmp(name, "toString") == 0) { return any_str(List_toString(l)); }
			/* Kingdom's Castle.morph: ARCHER_POSITIONS[i].slice() on an untyped element */
			if (strcmp(name, "slice") == 0) {
				return any_obj(List_slice(l, argc > 0 ? AS3_INT(any_to_num(argv[0])) : 0, argc > 1 ? AS3_INT(any_to_num(argv[1])) : 16777215));
			}
			if (strcmp(name, "concat") == 0) {
				As3List *out = List_slice(l, 0, 16777215);
				for (int i = 0; i < argc; i++)
					out = List_concat(out, argv[i]);
				return any_obj(out);
			}
			if (strcmp(name, "sort") == 0) {
				return any_obj(argc > 1 ? List_sort(l, 2, argv[0], argv[1]) : argc > 0 ? List_sort(l, 1, argv[0]) : List_sort(l, 0));
			}
			if (strcmp(name, "sortOn") == 0 && argc > 0) {
				return any_obj(argc > 1 ? List_sortOn(l, 2, argv[0], argv[1]) : List_sortOn(l, 1, argv[0]));
			}
			if (strcmp(name, "insertAt") == 0 && argc > 1) {
				List_splice(l, AS3_INT(any_to_num(argv[0])), 0, List_of(1, argv + 1));
				return ANY_UNDEF;
			}
			if (strcmp(name, "removeAt") == 0 && argc > 0) {
				As3List *gone = List_splice(l, AS3_INT(any_to_num(argv[0])), 1, NULL);
				return gone->length > 0 ? LIST_AT(gone, 0) : ANY_UNDEF;
			}
			if (argc > 0 && (strcmp(name, "forEach") == 0 || strcmp(name, "map") == 0 || strcmp(name, "filter") == 0 || strcmp(name, "some") == 0 ||
					strcmp(name, "every") == 0)) {
				return list_each(l, name[0] == 'f' ? name[1] : name[0], argv[0], argc > 1 ? argv[1] : ANY_UNDEF);
			}
			if (strcmp(name, "reverse") == 0) { return any_obj(List_reverse(l)); }
			if (strcmp(name, "unshift") == 0) {
				for (int i = argc - 1; i >= 0; i--)
					List_unshift(l, argv[i]);
				return any_num(l->length);
			}
			if (strcmp(name, "lastIndexOf") == 0 && argc > 0) { return any_num(argc > 1 ? List_lastIndexOfFrom(l, argv[0], any_to_num(argv[1])) : List_lastIndexOf(l, argv[0])); }
			/* XMLList methods (E4X): over every XML node of the list (SaveData: xml.vars.child(name).length()) */
			if (strcmp(name, "length") == 0) { return any_num(l->length); }
			if (strcmp(name, "child") == 0 || strcmp(name, "children") == 0 || strcmp(name, "elements") == 0 ||
				strcmp(name, "descendants") == 0 || strcmp(name, "text") == 0) {
				As3List *out = List_new();
				const char *what = argc > 0 ? any_to_str(argv[0]) : "*";
				for (uint32_t i = 0; i < l->length; i++) {
					Any it = LIST_AT(l, i);
					if (it.tag != ANY_T_OBJ || it.u.p == NULL || ((As3Object *)it.u.p)->klass != &As3Xml_class) {
						continue;
					}
					As3Xml *x = it.u.p;
					As3List *part = strcmp(name, "child") == 0 ? Xml_child(x, what ? what : "null") :
						strcmp(name, "children") == 0 ? Xml_children(x) : strcmp(name, "elements") == 0 ? Xml_elements(x, what ? what : "*") :
						strcmp(name, "descendants") == 0 ? Xml_descendants(x, what ? what : "*") : Xml_text(x);
					for (uint32_t j = 0; j < part->length; j++)
						List_push(out, LIST_AT(part, j));
				}
				return any_obj(out);
			}
			if (strcmp(name, "toXMLString") == 0) {
				const char *s = "";
				for (uint32_t i = 0; i < l->length; i++) {
					Any it = LIST_AT(l, i);
					const char *one = it.tag == ANY_T_OBJ && it.u.p && ((As3Object *)it.u.p)->klass == &As3Xml_class ? Xml_toXMLString(it.u.p) : any_to_str(it);
					s = i ? AS3_CAT(s, "\n", one ? one : "") : (one ? one : "");
				}
				return any_str(s);
			}
		}
		if (k == &As3Xml_class) {
			As3Xml *x = object.u.p;
			if (strcmp(name, "appendChild") == 0 && argc > 0) { return any_obj(Xml_appendChild(x, argv[0])); }
			if (strcmp(name, "name") == 0) { return any_str(x->name); }
			if (strcmp(name, "children") == 0) { return any_obj(Xml_children(x)); }
			if (strcmp(name, "toString") == 0) { return any_str(Xml_toString(x)); }
			if (strcmp(name, "toXMLString") == 0) { return any_str(Xml_toXMLString(x)); }
			if (strcmp(name, "attribute") == 0 && argc > 0) { return any_str(Xml_attr(x, any_to_str(argv[0]))); }
			if (strcmp(name, "child") == 0 && argc > 0) { return any_obj(Xml_child(x, any_to_str(argv[0]))); }
			if (strcmp(name, "elements") == 0) { return any_obj(Xml_elements(x, argc > 0 ? any_to_str(argv[0]) : "*")); }
			if (strcmp(name, "attributes") == 0) { return any_obj(Xml_attributes(x)); }
			if (strcmp(name, "copy") == 0) { return any_obj(Xml_copy(x)); }
			if (strcmp(name, "length") == 0) { return any_num(1); }
			if (strcmp(name, "localName") == 0) { return any_str(x->name); }
			if (strcmp(name, "parent") == 0) { return any_obj(x->parentNode); }
			if (strcmp(name, "childIndex") == 0) { return any_num(Xml_childIndex(x)); }
			if (strcmp(name, "hasOwnProperty") == 0 && argc > 0) { return any_bool(Xml_hasOwnProperty(x, any_to_str(argv[0]))); }
			if (strcmp(name, "text") == 0) { return any_obj(Xml_text(x)); }
			if (strcmp(name, "setName") == 0 && argc > 0) { Xml_setName(x, any_to_str(argv[0])); return ANY_UNDEF; }
		}
		if (k == &As3Closure_class && strcmp(name, "call") == 0) {
			return callv_this(object, argc > 0 ? argv[0] : ANY_UNDEF, argc > 0 ? argc - 1 : 0, argv + 1);
		}
		if (k == &As3Closure_class && strcmp(name, "apply") == 0) {
			/* f.apply(thisArg, args): the items of args as the arguments (thisArg: `this` of a function expression; a method closure keeps its object) */
			As3List *l = argc > 1 ? (As3List *)any_to_obj(argv[1]) : NULL;
			if (l != NULL && !as3_is_list_class(l->klass)) {
				l = NULL;
			}
			return callv_this(object, argc > 0 ? argv[0] : ANY_UNDEF, l ? (int)l->length : 0, l ? List_anys(l) : NULL);
		}
	}
	const As3MethodInfo *m = find_method(k, name, scope);
	if (m != NULL) {
		if (m->thunk != NULL) {
			return m->thunk(isClass ? NULL : object.u.p, argc, argv);
		}
		missing("method has no thunk (as2c: its parameters are not simple)", object, name);
		return ANY_UNDEF;
	}
	/* a field that holds a function */
	const As3FieldInfo *f = find_field(k, name, isClass, scope);
	if (f != NULL) {
		return callv_this(field_read(f, object.u.p), object, argc, argv);
	}
	char accessor[96];
	snprintf(accessor, sizeof accessor, "get_%s", name);
	const As3MethodInfo *g = find_method(k, accessor, scope);
	if (g != NULL && g->thunk != NULL) { /* a getter that gives a function */
		return callv_this(g->thunk(isClass ? NULL : object.u.p, 0, NULL), object, argc, argv);
	}
	if (isClass) {
		ClassExtra *e = class_extra(k, false);
		if (e != NULL && Dict_has(e->props, name)) { /* Math.isNaN = function... then Math.isNaN(x) */
			return callv_this(Dict_gets(e->props, name), object, argc, argv);
		}
	} else {
		Any pf;
		if (useProto && proto_find(k, name, &pf)) {
			return callv_this(pf, object, argc, argv);
		}
		if (dyn_slot(object.u.p, k) != NULL) { /* a function stored in a dynamic object's property */
			As3Dict *props = dyn_props(object.u.p, k, false);
			if (props != NULL && Dict_has(props, name)) {
				return callv_this(Dict_gets(props, name), object, argc, argv);
			}
		}
	}
	missing("no such method", object, name);
	return ANY_UNDEF;
}

Any dyn_index(Any object, Any key)
{
	return dyn_index_in(AS3_SCOPE_ALL, object, key);
}

/* a number that is a byte's place. An untyped ByteArray's [i] went by the NAME of the place ("1234567"): a text
   made and read for every byte, 13 s for 500 000 sound samples on the 3DS (Level Up!'s song, 2026-12-04) */
static bool byte_index(const As3Class *k, Any key, int32_t *index)
{
	if (key.tag != ANY_T_NUM || !(key.u.n >= 0 && key.u.n < 2147483647.0) || !as3_is_bytes_class(k)) {
		return false;
	}
	*index = (int32_t)key.u.n;
	return *index == key.u.n;
}

Any dyn_index_in(const As3Class *scope, Any object, Any key)
{
	if (object.tag == ANY_T_OBJ) {
		const As3Class *k = ((As3Object *)object.u.p)->klass;
		int32_t at;
		if (as3_is_list_class(k) && key.tag == ANY_T_NUM) {
			return List_get(object.u.p, AS3_INT(key.u.n));
		}
		if (as3_is_list_class(k) && key.tag == ANY_T_STR) {
			Number n = as3_str_num(key.u.s);
			if (!isnan(n)) {
				return List_get(object.u.p, AS3_INT(n));
			}
		}
		if (k == &As3Dict_class) {
			return Dict_get(object.u.p, key);
		}
		if (k == &As3Xml_class && key.tag == ANY_T_NUM) {
			return key.u.n == 0 ? object : ANY_UNDEF;
		}
		if (byte_index(k, key, &at)) { /* after the lists and the Dictionary: they are far more often here */
			return any_num(As3Bytes_get(object.u.p, at));
		}
	}
	if (object.tag == ANY_T_STR && key.tag == ANY_T_NUM) {
		return any_str(as3_str_charAt(object.u.s, AS3_INT(key.u.n)));
	}
	const char *name = any_to_str(key);
	return dyn_get_in(scope, object, name ? name : "null");
}

Any dyn_call_index_in(const As3Class *scope, Any object, Any key, int argc, const Any *argv)
{
	if (key.tag == ANY_T_STR && key.u.s != NULL) {
		return dyn_callv_in(scope, object, key.u.s, argc, argv);
	}
	return callv_this(dyn_index_in(scope, object, key), object, argc, argv);
}

Any dyn_index_set(Any object, Any key, Any value)
{
	return dyn_index_set_in(AS3_SCOPE_ALL, object, key, value);
}

Any dyn_index_set_in(const As3Class *scope, Any object, Any key, Any value)
{
	if (object.tag == ANY_T_OBJ) {
		const As3Class *k = ((As3Object *)object.u.p)->klass;
		int32_t at;
		if (as3_is_list_class(k)) {
			Number n = any_to_num(key);
			if (!isnan(n)) {
				return List_set(object.u.p, AS3_INT(n), value);
			}
		}
		if (k == &As3Dict_class) {
			return Dict_set(object.u.p, key, value);
		}
		if (byte_index(k, key, &at)) {
			As3Bytes_set(object.u.p, at, AS3_INT(any_to_num(value)));
			return value;
		}
	}
	const char *name = any_to_str(key);
	return dyn_set_in(scope, object, name ? name : "null", value);
}

bool dyn_has(Any object, Any name)
{
	return dyn_has_in(AS3_SCOPE_ALL, object, name);
}

bool dyn_has_in(const As3Class *scope, Any object, Any name)
{
	const char *n = any_to_str(name);
	bool isClass;
	if (object.tag == ANY_T_POINT || object.tag == ANY_T_RECT || object.tag == ANY_T_RAW) {
		return n != NULL && struct_member(object, n) != NULL;
	}
	const As3Class *k = class_of(object, &isClass);
	if (k == NULL || n == NULL) {
		return false;
	}
	if (!isClass) {
		/* a Dictionary's object key by its identity, as d[key] stores it (audit LSCAN-03) */
		if (k == &As3Dict_class) {
			return Dict_has(object.u.p, key_str(name));
		}
		if (k == &As3Xml_class) {
			return Xml_hasOwnProperty(object.u.p, n);
		}
		if (as3_is_list_class(k)) {
			/* an index is a whole number written as such ("1", not "0.5" nor "01"); "length" is there;
			   any other name is a dynamic property (audit LSCAN-04) */
			Number i = as3_str_num(n);
			if (!isnan(i) && i >= 0 && i == floor(i) && i < 4294967295.0 && as3_streq(any_to_str(any_num(i)), n)) {
				return i < ((As3List *)object.u.p)->length && list_has_item((As3List *)object.u.p, (uint32_t)i);
			}
			if (strcmp(n, "length") == 0) {
				return true;
			}
		}
	}
	if (!isClass) {
		As3Dict *props = dyn_props(object.u.p, k, false);
		if (props != NULL && Dict_has(props, n)) {
			return true;
		}
	}
	return find_field(k, n, isClass, scope) != NULL || find_method(k, n, scope) != NULL || find_method(k, AS3_CAT("get_", n), scope) != NULL;
}

/* E4X delete x.name / delete x.@name: every child element of that name, or the attribute, goes. On an
   XMLList, from each XML in it. It did nothing before: Snailiad's save deletes <mapData> before it appends
   the new one, and the save grew one more each time (audit AUD-001, T_AuditXml) */
static bool xml_delete(As3Xml *x, const char *name)
{
	if (x == NULL || name == NULL) {
		return false;
	}
	if (name[0] == '@') {
		for (uint32_t i = 0; i < x->attrCount; i++)
			if (strcmp(x->attrNames[i], name + 1) == 0) {
				for (uint32_t j = i + 1; j < x->attrCount; j++) {
					x->attrNames[j - 1] = AS3_WB(const char *, x->attrNames[j]);
					x->attrValues[j - 1] = AS3_WB(const char *, x->attrValues[j]);
				}
				x->attrCount--;
				return true;
			}
		return true;
	}
	As3List *kept = List_new();
	for (uint32_t i = 0; i < x->childList->length; i++) {
		As3Xml *c = LIST_AT(x->childList, i).u.p;
		if (strcmp(name, "*") == 0 || strcmp(c->name, name) == 0) {
			c->parentNode = NULL;
		} else {
			List_push(kept, LIST_AT(x->childList, i));
		}
	}
	x->childList = AS3_WB(As3List *, kept);
	return true;
}

bool dyn_delete(Any object, Any key)
{
	if (is_xml(object) && key.tag == ANY_T_STR) {
		return xml_delete(object.u.p, key.u.s);
	}
	if (object.tag == ANY_T_OBJ && object.u.p != NULL && key.tag == ANY_T_STR && as3_is_list_class(((As3Object *)object.u.p)->klass)) {
		const As3List *l = object.u.p;
		bool xmlList = l->length > 0;
		for (uint32_t i = 0; i < l->length; i++)
			xmlList = xmlList && is_xml(LIST_AT(l, i));
		if (xmlList) {
			for (uint32_t i = 0; i < l->length; i++)
				xml_delete(LIST_AT(l, i).u.p, key.u.s);
			return true;
		}
	}
	if (object.tag == ANY_T_OBJ && as3_is_list_class(((As3Object *)object.u.p)->klass) && key.tag == ANY_T_NUM) {
		/* delete xmlList[i]: an XML node leaves its parent */
		Any item = List_get(object.u.p, AS3_INT(key.u.n));
		As3Xml *x = item.tag == ANY_T_OBJ && ((As3Object *)item.u.p)->klass == &As3Xml_class ? item.u.p : NULL;
		if (x != NULL && x->parentNode != NULL) {
			As3List *siblings = x->parentNode->childList;
			int32_t at = List_indexOf(siblings, item);
			if (at >= 0) {
				List_splice(siblings, at, 1, NULL);
			}
			x->parentNode = NULL;
			return true;
		}
	}
	if (object.tag == ANY_T_OBJ && as3_is_list_class(((As3Object *)object.u.p)->klass) && (key.tag == ANY_T_NUM || key.tag == ANY_T_STR)) {
		/* delete a[i] on an Array: the item becomes a hole, the length stays (audit LSCAN-10) */
		As3List *l = object.u.p;
		Number i = key.tag == ANY_T_NUM ? key.u.n : as3_str_num(key.u.s);
		if (l->vector == 0 && !isnan(i) && i >= 0 && i == floor(i) && i < 4294967295.0 &&
		    (key.tag == ANY_T_NUM || as3_streq(any_to_str(any_num(i)), key.u.s))) {
			if (i < l->length) {
				list_put_hole(l, (uint32_t)i);
				list_sync(l);
			}
			return true;
		}
	}
	if (object.tag == ANY_T_OBJ && ((As3Object *)object.u.p)->klass == &As3Dict_class) {
		return Dict_delete(object.u.p, key_str(key)) /* an object key: by identity */;
	}
	if (object.tag == ANY_T_OBJ) {
		As3Dict *props = dyn_props(object.u.p, ((As3Object *)object.u.p)->klass, false);
		if (props != NULL) {
			return Dict_delete(props, any_to_str(key));
		}
	}
	return false;
}

As3List *any_values(Any object)
{
	if (object.tag != ANY_T_OBJ) {
		return NULL;
	}
	const As3Class *k = ((As3Object *)object.u.p)->klass;
	if (as3_is_list_class(k)) {
		return object.u.p;
	}
	if (k == &As3Xml_class) { /* for each over one XML node visits that node (an XMLList of one) */
		As3List *one = List_new();
		List_push(one, object);
		return one;
	}
	As3List *out = List_new();
	const As3Dict *d = k == &As3Dict_class ? object.u.p : dyn_props(object.u.p, k, false);
	if (d != NULL) {
		for (uint32_t i = 0; i < d->length; i++)
			if (d->keys[i] != NULL) {
				List_push(out, d->values[i]);
			}
	}
	return out;
}

As3List *any_keys(Any object)
{
	As3List *out = List_new();
	if (object.tag != ANY_T_OBJ) {
		return out;
	}
	const As3Class *k = ((As3Object *)object.u.p)->klass;
	if (as3_is_list_class(k)) {
		for (uint32_t i = 0; i < ((As3List *)object.u.p)->length; i++)
			if (list_has_item((As3List *)object.u.p, i)) { /* a hole is not enumerated; a set undefined is (LSCAN-11) */
				List_push(out, any_num(i));
			}
	} else {
		/* a Dictionary / Object, or the run-time properties of a dynamic class's object */
		const As3Dict *d = k == &As3Dict_class ? object.u.p : dyn_props(object.u.p, k, false);
		if (d != NULL && d->weakKeys && d->weakSweep != as3_gc_runs) {
			dict_purge((As3Dict *)d);
		}
		for (uint32_t i = 0; d != NULL && i < d->length; i++) {
			if (d->keys[i] == NULL) {
				continue;
			}
			Any key = d->keyObjects != NULL ? d->keyObjects[i] : ANY_UNDEF;
			if (key.tag == ANY_T_RAW) { /* a weak key's cell (LSCAN-08) */
				key = *(void **)key.u.p != NULL ? any_obj(*(void **)key.u.p) : ANY_UNDEF;
			}
			List_push(out, key.tag != ANY_T_UNDEF ? key : any_str(d->keys[i]));
		}
	}
	return out;
}

static bool is_real_class(const void *k)
{
	extern const As3Class *const As3_classTable[];
	if (is_builtin_class(k)) {
		return true;
	}
	for (int i = 0; As3_classTable[i] != NULL; i++)
		if (As3_classTable[i] == k) {
			return true;
		}
	for (const As3ClassInfo *ci = As3_reflectTable; ci != NULL && ci->klass != NULL; ci++)
		if (ci->klass == k) {
			return true;
		}
	return false;
}

Any any_classref(const void *klass)
{
	if (klass == NULL) {
		return ANY_NULL;
	}
	return is_real_class(klass) ? any_class(klass) : any_str((const char *)klass);
}

const void *any_to_classref(Any a)
{
	if (a.tag == ANY_T_STR) {
		return a.u.s;
	}
	return any_to_obj(a);
}

Any as3_newv(const void *klass, int argc, const Any *argv)
{
	const As3Class *k = klass;
	if (k == NULL) {
		as3_warn("new on a null class", "as3_new");
		return ANY_NULL;
	}
	{
		/* An AS3 `Class` value is either a real class or an [Embed] (in C: the path of the file).
		   `new EmbeddedImage()` gives a Bitmap. Real classes are the ones in the class tables. */
		extern const As3Class *const As3_classTable[];
		bool real = false;
		for (int i = 0; As3_classTable[i] != NULL && !real; i++)
			real = As3_classTable[i] == k;
		for (const As3ClassInfo *ci = As3_reflectTable; ci != NULL && ci->klass != NULL && !real; ci++)
			real = ci->klass == k;
		if (!real) {
			return Embed_object((const char *)klass);
		}
	}
	const As3MethodInfo *m = find_method(k, "$new", AS3_SCOPE_ALL);
	if (m != NULL && m->thunk != NULL) {
		return m->thunk(NULL, argc, argv);
	}
	if (k->construct != NULL && argc == 0) {
		return any_obj(k->construct());
	}
	as3_warn("new on a class value: no constructor thunk", k->name);
	return ANY_NULL;
}

/* ---- small helpers for translated code ------------------------------------------------------------------- */

void *as3_copy(const void *value, size_t size)
{
	void *p = as3_alloc(size);
	memcpy(p, value, size);
	return p;
}

/* ADAPTATION: the game uses ByteArray.writeObject + readObject only to make a deep copy of an
   Object tree (AMF serialisation in Flash). The bytes are never looked at, so the tree itself is kept. */
Any any_deep_copy(Any value)
{
	if (value.tag != ANY_T_OBJ) {
		return value;
	}
	const As3Class *k = ((As3Object *)value.u.p)->klass;
	if (as3_is_list_class(k)) {
		const As3List *l = value.u.p;
		As3List *out = List_sized((int32_t)l->length);
		for (uint32_t i = 0; i < l->length; i++)
			List_set(out, (int32_t)i, any_deep_copy(LIST_AT(l, i)));
		return any_obj(out);
	}
	if (k == &As3Dict_class) {
		const As3Dict *d = value.u.p;
		As3Dict *out = Dict_new();
		for (uint32_t i = 0; i < d->length; i++)
			if (d->keys[i] != NULL) {
				Dict_sets(out, d->keys[i], any_deep_copy(d->values[i]));
			}
		return any_obj(out);
	}
	if (k == &As3Xml_class) {
		return any_obj(Xml_copy(value.u.p));
	}
	return value;
}

As3Xml *as3_describeType(Any klass)
{
	As3Xml *type = xml_new("type");
	if (klass.tag != ANY_T_CLASS) {
		return type;
	}
	const As3ClassInfo *ci = info_of(klass.u.p);
	if (ci == NULL) {
		as3_warn("describeType: class has no reflection table", ((const As3Class *)klass.u.p)->name);
	}
	for (uint32_t i = 0; ci != NULL && i < ci->fieldCount; i++)
		if (ci->fields[i].address != NULL) {
			As3Xml *v = xml_new("variable");
			xml_add_attr(v, "name", ci->fields[i].name);
			Xml_appendChild(type, any_obj(v));
		}
	return type;
}

As3List *List_fromArray(const struct As3Array *array)
{
	const As3Array *a = (const As3Array *)array;
	As3List *l = List_new();
	for (uint32_t i = 0; a != NULL && i < a->length; i++)
		List_push(l, any_obj(a->items[i]));
	l->source = (struct As3Array *)a; /* after the pushes: they must not write back */
	return l;
}

As3List *List_ofPointers(void *const *items, uint32_t count)
{
	As3List *l = List_sized((int32_t)(items != NULL ? count : 0));
	for (uint32_t i = 0; items != NULL && i < count; i++)
		LIST_PUT(l, i, any_obj(items[i]));
	return l;
}

As3List *List_ofInts(const int32_t *items, uint32_t count, bool isUnsigned)
{
	As3List *l = List_sized((int32_t)(items != NULL ? count : 0));
	for (uint32_t i = 0; items != NULL && i < count; i++)
		LIST_PUT(l, i, any_num(isUnsigned ? (Number)(uint32_t)items[i] : (Number)items[i]));
	return l;
}

struct BitmapData;
struct BitmapData *Embed_bitmapData(const char *embedName); /* flash/flash.h */
void *NativeBitmap_new(struct BitmapData *bitmapData);
extern const As3Class NativeBitmap_class;

/* `new EmbeddedClass()` where the class is only known at run time (`new CSV_Data.minimap_csv[name]`).
   Flash: a picture gives a Bitmap, any other file (mimeType="application/octet-stream": csv, xml,
   txt...) a ByteArray, whose String() is the text. Before, every embed was taken for a picture:
   Anodyne's minimaps loaded nothing (width 0, then a division by zero in arrayToCSV). */
static bool is_picture(const char *path)
{
	const char *dot = strrchr(path, '.');
	if (dot == NULL) {
		return false;
	}
	char ext[8] = {0};
	for (int i = 0; i < 7 && dot[i + 1]; i++)
		ext[i] = (char)((dot[i + 1] >= 'A' && dot[i + 1] <= 'Z') ? dot[i + 1] + 32 : dot[i + 1]);
	return !strcmp(ext, "png") || !strcmp(ext, "jpg") || !strcmp(ext, "jpeg") || !strcmp(ext, "gif");
}

Any Embed_object(const char *embedName)
{
	if (embedName != NULL && !is_picture(embedName)) {
		/* a sound ([Embed] mp3 / wav): flash.media.Sound of the AS3 library when the program has it */
		const char *dot = strrchr(embedName, '.');
		const As3Class *sound = as3_class_named("Sound");
		if (sound != NULL && dot != NULL && (!strcmp(dot, ".mp3") || !strcmp(dot, ".wav") || !strcmp(dot, ".MP3") || !strcmp(dot, ".WAV"))) {
			Any s = as3_newv(sound, 0, NULL);
			dyn_callv(s, "loadEmbedded", 1, (Any[]){any_str(embedName)});
			return s;
		}
		return any_obj(Embed_bytes(embedName));
	}
	/* translated Flixel: flash.display.Bitmap of the AS3 library (a DisplayObject), else the engine's holder */
	const As3Class *bitmap = as3_class_named("Bitmap");
	if (bitmap != NULL && bitmap != (const As3Class *)&NativeBitmap_class) {
		return as3_newv(bitmap, 1, (Any[]){any_raw(Embed_bitmapData(embedName))});
	}
	return any_obj(NativeBitmap_new(Embed_bitmapData(embedName)));
}
