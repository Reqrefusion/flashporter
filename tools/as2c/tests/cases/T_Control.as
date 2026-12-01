package
{
	// statements: switch (strings, fall-through, default in the middle), variables used above their
	// declaration (AS3 hoisting: Anodyne's Sage_Boss), loops, || and && returning values
	public class T_Control
	{
		public static function sw(s:String):String
		{
			var r:String = "";
			switch (s) {
				case "a":
					r += "A";
				case "b":
					r += "B";
					break;
				default:
					r += "D";
				case "c":
					r += "C";
					break;
			}
			return r;
		}

		public static function hoist(n:int):int
		{
			switch (n) {
				case 0:
					return off; // declared further down: 0 here
			}
			var off:int = n * 10;
			return off;
		}

		public static function run():void
		{
			trace(sw("a"), sw("b"), sw("c"), sw("z"));
			trace(hoist(0), hoist(2));
			var s:String = null;
			trace(s || "default");
			var z:Object = 0;
			trace(z || 5, 3 && 4);
			var i:int = 0;
			var t:int = 0;
			while (i < 5) {
				i++;
				if (i == 2) continue;
				if (i == 4) break;
				t += i;
			}
			trace(t);
			do {
				i--;
			} while (i > 0);
			trace(i);
			var k:int = 5;
			k *= 2;
			k -= 3;
			k <<= 1;
			k %= 5;
			trace(k);
			trace(Helper.apply(Helper.inc, 4));
			var res:Array = [];
			for (var j:int = 0; j < 3; j++) {
				for (var q:int = 0; q < 3; q++) {
					if (q > j) break;
					res.push(j * 10 + q);
				}
			}
			trace(res);
			var flag:Boolean = !(i > 0) && t == 4;
			trace(flag ? "yes" : "no");
		}
	}
}
