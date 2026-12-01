package
{
	import flash.display.BitmapData;
	import flash.geom.Point;
	import flash.geom.Rectangle;

	// AS3 evaluates every argument from left to right, also one the converted call does not need
	// (audit AUD-005: copyPixels with a null alpha bitmap dropped the alphaPoint expression).
	// A parameter changed in a try and read in the catch keeps the changed value (AUD-006: C's longjmp
	// leaves a non-volatile local that changed after setjmp undefined; seen with optimization only).
	public class T_AuditOrder
	{
		private static var log:String = "";
		private static var bmp:BitmapData = new BitmapData(4, 4, true, 0);

		private static function t(s:String):BitmapData { log += s; return bmp; }
		private static function r(s:String):Rectangle { log += s; return new Rectangle(0, 0, 2, 2); }
		private static function p(s:String):Point { log += s; return new Point(0, 0); }
		private static function g(s:String):Boolean { log += s; return false; }

		private static function f(x:int, y:Number):String
		{
			var k:int = 1;
			try {
				x = 5;
				y = 2.5;
				k = 3;
				throw new Error("e");
			} catch (e:Error) {
				return x + " " + y + " " + k;
			}
			return "none";
		}

		public static function run():void
		{
			t("T").copyPixels(t("S"), r("R"), p("P"), null, p("A"), g("G"));
			trace(log);
			trace(f(1, 1));
		}
	}
}
