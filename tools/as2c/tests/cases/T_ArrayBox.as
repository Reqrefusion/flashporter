package
{
	// Array items are stored in 8 bytes (as3rt.h AnyBox, 2026-11-22: Snailiad's world map did not fit in
	// the 3DS's memory with 16-byte items). Every kind of value must come back as it went in: the special
	// numbers (NaN, both infinities, -0, the largest and smallest), booleans, null and undefined (holes),
	// strings and objects; and a big Array grown item by item (its storage grows in place) keeps its
	// objects alive through collections.
	public class T_ArrayBox
	{
		public static function run():void
		{
			var nan:Number = 0 / 0;
			// (the smallest NORMAL number: the 3DS's FPU makes a denormal such as 4.9e-324 zero, as3.h)
			var a:Array = [nan, 1 / 0, -1 / 0, -0.0, 0, 1.7976931348623157e308, 2.2250738585072014e-308, -2.5, 4294967295, -2147483648];
			trace(isNaN(a[0]), a[1], a[2], 1 / a[3], a[4], a[5] == Number.MAX_VALUE, a[6] > 0, a[7], a[8], a[9]);
			var b:Array = [true, false, null, undefined, "", "text", {k: 7}];
			trace(b[0], b[1], b[2], b[3], b[4] === "", b[5], b[6].k);
			trace(b[2] === null, b[3] === undefined, typeof b[0], typeof b[3]);
			var h:Array = [];
			h[3] = "x";
			trace(h.length, h[0] === undefined, h[3]);
			// sorting moves boxed items around
			var s:Array = [3, -1 / 0, 2, 1 / 0];
			s.sort(Array.NUMERIC);
			trace(s[0], s[1], s[2], s[3]);
			// a big Array of objects and numbers, grown one item at a time past the in-place growth size
			var big:Array = [];
			for (var i:int = 0; i < 20000; i++)
				big.push(i % 3 == 0 ? {v: i} : i * 0.5);
			var sum:Number = 0;
			var objs:int = 0;
			for (i = 0; i < big.length; i++) {
				if (big[i] is Number)
					sum += big[i];
				else {
					objs++;
					sum += big[i].v;
				}
			}
			trace(big.length, objs, sum);
			var v:Vector.<Object> = new Vector.<Object>();
			v.push(nan, true, "s", null);
			trace(isNaN(Number(v[0])), v[1], v[2], v[3]);
			var c:Array = a.concat(b).slice(9, 13);
			trace(c.length, c[0], c[1], c[2], c[3]);
			trace(b.indexOf(null), b.indexOf("text"), a.indexOf(-2.5), b.join("|").length);
		}
	}
}
