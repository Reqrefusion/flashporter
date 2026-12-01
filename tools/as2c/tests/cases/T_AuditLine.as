package
{
	import flash.utils.ByteArray;
	import flash.utils.Dictionary;

	// The translated-line audit (AS2C_TRANSLATED_LINE_AUDIT_2026-11-25.md, LSCAN-01..14): each line is
	// what Flash Player prints.
	public class T_AuditLine
	{
		private static var log:String = "";

		private static function n(tag:String, v:*):*
		{
			log += tag;
			return v;
		}

		public static function run():void
		{
			// LSCAN-01: a chained assignment of a ternary (frame = flag = c ? 0 : 2): flag gets 0
			var cond:Boolean = true;
			var flag:Boolean = true;
			var frame:int = 5;
			frame = flag = cond ? 0 : 2;
			trace("01", frame, flag);

			// LSCAN-02: arguments.length through a Class value
			var cls:Class = AuditLineCtor;
			new AuditLineCtor("X");
			new cls("X");

			// LSCAN-03: `in` on a Dictionary with object keys
			var d:Dictionary = new Dictionary();
			var a:Object = {};
			var b:Object = {};
			d[a] = 7;
			trace("03", d[a], a in d, b in d);

			// LSCAN-08: new Dictionary(weakKeys) evaluates its argument; a live weak key works as any key
			log = "";
			var wd:Dictionary = new Dictionary(n("W", true));
			wd[a] = 3;
			var wkeys:int = 0;
			for (var wk:* in wd)
				wkeys += wk == a ? 1 : 100;
			trace("08", log, wd[a], a in wd, wkeys);

			// LSCAN-04: `in` on an Array
			var items:Array = [1, 2];
			trace("04", "length" in items, "1" in items, "0.5" in items, "2" in items);

			// LSCAN-05: `in` and delete evaluate left to right
			log = "";
			var o:Object = {k: 1};
			var had:Boolean = n("K", "k") in n("C", o);
			delete n("C", o)[n("K", "k")];
			trace("05", log, had, o.k);

			// LSCAN-06: the closing tag of an E4X literal is an expression too
			log = "";
			var x:XML = <{n("O", "a")}>{7}</{n("C", "a")}>;
			trace("06", log, x.name(), x);

			// LSCAN-09: receiver, index, then the right side
			log = "";
			var arr:Array = [0, 1, 2];
			var got:* = n("A", arr)[n("I", 1)];
			n("A", arr)[n("I", 2)] = n("R", 9);
			trace("09", log, got, arr);

			// LSCAN-10: delete of an Array index leaves a hole
			var del:Array = [10, 20, 30];
			trace("10", delete del[1], del.length, del[1]);

			// LSCAN-11: an undefined that was stored is an item for for-in / for-each
			var und:Array = [undefined, 42];
			var keys:int = 0, vals:int = 0;
			for (var key:String in und)
				keys++;
			for each (var v:* in und)
				vals++;
			trace("11", keys, vals);

			// LSCAN-12: a length that is not a whole number >= 0
			for each (var len:* in [-1, 1.5]) {
				try {
					trace("12", new Array(len).length);
				} catch (e:RangeError) {
					trace("12", "RangeError", e.errorID);
				}
			}

			// LSCAN-13: sortOn with several fields
			var rows:Array = [{n: "A", z: 1, t: 1}, {n: "B", z: 2, t: 1}, {n: "C", z: 1, t: 2}];
			rows.sortOn(["z", "t"], [Array.NUMERIC, Array.NUMERIC]);
			trace("13", rows[0].n, rows[1].n, rows[2].n);

			// F3DS-06: objectEncoding = 0 (AMF0) is refused, not written as AMF3; the default is AMF3
			var amf0:ByteArray = new ByteArray();
			amf0.objectEncoding = 0;
			amf0.writeInt(1);
			try {
				amf0.writeObject(42);
				trace("f6", "written", amf0.length);
			} catch (e:Error) {
				trace("f6", "refused", e.errorID, amf0.objectEncoding);
			}
			var amf3:ByteArray = new ByteArray();
			amf3.writeObject(42);
			trace("f6", amf3.objectEncoding, amf3.length, amf3[0]);

			// LSCAN-14: an inner sort that throws, caught in the outer comparator
			var outer:Array = [1, 2, 3, 4];
			var first:Boolean = true;
			try {
				outer.sort(function(p:int, q:int):int {
					if (first) {
						first = false;
						try {
							[2, 1].sort(function(r:int, s:int):int { throw new Error("inner"); });
						} catch (e:Error) {
						}
					}
					return q - p;
				});
				trace("14", outer);
			} catch (e:Error) {
				trace("14", "unexpected-throw", e.message);
			}
		}
	}
}
