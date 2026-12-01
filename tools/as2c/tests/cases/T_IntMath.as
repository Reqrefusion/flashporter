package
{
	// int / uint arithmetic is Number arithmetic in AS3: only a store into an int / uint cuts the
	// value (ToInt32 / ToUint32). C's int32_t overflowed instead (and that is undefined behaviour).
	// Comparing a uint with a negative int compares the values. Expected values: the AS3 rules
	// (ECMA-262 ToInt32, AVM2 int/uint), checked against as3-js's rule (double + `>> 0` on store).
	public class T_IntMath
	{
		public static function run():void
		{
			var w:int = 2147483647;
			trace(w + 1, w + w, -w - 2, w * 2);
			var k:int = w + 1;
			var w2:int = w * 2;
			var sq:int = w * w; // the double product is rounded: 4611686014132420608 -> 0 (not 1)
			trace(k, w2, sq);
			var u:uint = 0;
			trace(u - 1);
			var u2:uint = u - 1;
			trace(u2, u2 > -1, u2 == -1, -1 < u2, u2 != -1);
			var m:int = -2147483648;
			var mm:int = -m;
			trace(-m, mm);
			var big:uint = 4294967295;
			trace(big + 1, big * big == 18446744065119617024);
			var c:int = 2147483647;
			c += 1;
			trace(c);
			c = 2147483647;
			c *= 2;
			trace(c);
			var q:int = 2147483647;
			q++;
			trace(q);
			var x:int = 3;
			var y:int = 4;
			trace(x * 16 + y, (x - y) * 2, x / y, -x, x + y > 6);
			var arr:Array = [10, 20, 30];
			trace(arr[x - 1], arr[y - 3]);
		}
	}
}
