package
{
	import flash.utils.ByteArray;

	// Built-in method arguments the code audit found dropped or crashing (AUD-031, AUD-032, AUD-035,
	// AUD-033, AUD-034). Flash Player:
	//   indexOf/lastIndexOf(v, fromIndex) start at fromIndex; concat takes any number of arguments
	//   a null String argument is "null" (join, replace, match)
	//   String.match("/a"): a String pattern is the RegExp source "/a", it matches "/a" literally
	//   ByteArray: a read past the end is EOFError #2030; a length too big for memory is an error,
	//   never a write outside the bytes
	public class T_AuditArgs
	{
		public static function run():void
		{
			var a:Array = [1, 2, 1, 2];
			trace(a.indexOf(1, 1), a.indexOf(2, -1), a.lastIndexOf(1, 1), a.lastIndexOf(2, -2), a.indexOf(1, 9));
			trace(a.concat([3], [4, 5], 6), a.concat().length, a.length);
			var v:Vector.<int> = Vector.<int>([7, 8, 7]);
			trace(v.indexOf(7, 1), v.lastIndexOf(7, 1));

			var s:String = null;
			trace([1, 2].join(s));
			trace("anullb".replace(s, "-"));
			trace("anullb".match(s), "a/a".match("/a"), "/a".match("/a"));

			var src:ByteArray = new ByteArray();
			src.writeByte(9);
			src.position = 0;
			var dst:ByteArray = new ByteArray();
			try {
				src.readBytes(dst, 4294967295, 1);
				trace("no error", dst.length);
			} catch (e:Error) {
				trace("readBytes offset", e is RangeError || e is Error);
			}
			src.position = 0;
			try {
				src.readBytes(dst, 0, 5);
				trace("no error");
			} catch (e2:Error) {
				trace("readBytes past end", e2.errorID);
			}
			var big:ByteArray = new ByteArray();
			try {
				big.length = 0xFFFFFFFF;
				trace("no error");
			} catch (e3:Error) {
				trace("length 0xFFFFFFFF", big.length);
			}
			try {
				big.length = 0x80000000;
				trace("no error");
			} catch (e4:Error) {
				trace("length 0x80000000", big.length);
			}
		}
	}
}
