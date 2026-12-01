package
{
	// parseInt(s, radix): the radix was dropped (every string was read as decimal: parseInt("7f", 16) was 7),
	// and SharedObject's ByteArray, kept as hex, came back wrong (2026-11-23)
	public class T_ParseInt
	{
		public static function run():void
		{
			trace(parseInt("7f", 16), parseInt("80", 16), parseInt("ff", 16), parseInt("FF", 16), parseInt("0x1F", 16));
			trace(parseInt("101", 2), parseInt("777", 8), parseInt("zz", 36), parseInt("12", 10), parseInt("19", 8));
			trace(parseInt("0x1F"), parseInt("42abc"), parseInt("  -12"), parseInt("abc"), parseInt("10", 1), parseInt("10", 37));
			var r:* = 16;
			trace(parseInt("c0", r), parseInt("c0", 0), parseInt("-ff", 16));
		}
	}
}
