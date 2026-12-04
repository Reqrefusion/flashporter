package
{
	// a % b of whole numbers is computed without fmod (as3.h as3_mod, as3rt.h as3_imod): the same results
	public class T_WholeModulo
	{
		private static function n(a:Number, b:Number):String
		{
			return String(a % b);
		}

		public static function run():void
		{
			trace(n(7, 3), n(-7, 3), n(7, -3), n(-7, -3), n(7.5, 2), n(7, 2.5), n(0.5, 3), n(6, 3));
			trace(n(5, 0), n(0, 5), n(NaN, 5), n(5, NaN), n(Infinity, 5), n(5, Infinity), 1 / (-6 % 3), 1 / (-0 % 3));
			trace(n(4294967295, 10), n(4294967296, 10), n(4294967295, 4294967295), n(9007199254740991, 1000), n(3, 4294967295));
			var i:int = -2147483648, j:int = -1, k:int = 17, u:uint = 4294967295, w:uint = 1000;
			trace(i % j, i % k, k % i, -k % 5, u % w, u % k, w % u);
			k %= 5;
			u %= 7;
			trace(k, u);
		}
	}
}
