package
{
	// Instances of a `dynamic` class take properties that the class does not declare (AS3: Object,
	// Error, MovieClip, URLVariables and every class declared dynamic). for-in lists only those
	// added properties; delete removes them; `in` / hasOwnProperty see them.
	public class T_Dynamic
	{
		public static function run():void
		{
			var b:DynBag = new DynBag();
			b.extra = "x";
			b["k" + 1] = 5;
			trace(b.fixed, b.extra, b.k1, "extra" in b, b.hasOwnProperty("k1"), "fixed" in b);
			var keys:Array = [];
			for (var k:String in b)
				keys.push(k);
			keys.sort();
			trace(keys);
			delete b.extra;
			trace(b.extra, "extra" in b);
			var e:Error = new Error("m");
			e.code = 7;
			trace(e.code, e.message);
			var u:* = b;
			u.more = true;
			trace(u.more, b.more, u.fixed);
		}
	}
}
