package
{
	import flash.display.BitmapData;
	import flash.filters.BlurFilter;
	import flash.geom.Point;
	import flash.geom.Rectangle;

	// Calls the converter rewrites (2026-11-22): every argument and the object must be evaluated
	// exactly once, left to right. bitmapData.applyFilter(...) becomes filter.applyTo(...) and
	// copyPixels with an alpha bitmap becomes copyPixelsMasked(...).
	public class T_EvalOnce
	{
		private static var log:String = "";
		private static var bd:BitmapData = new BitmapData(8, 8, true, 0xFF808080);

		private static function target(tag:String):BitmapData { log += tag; return bd; }
		private static function src(tag:String):BitmapData { log += tag; return bd; }
		private static function rect(tag:String):Rectangle { log += tag; return new Rectangle(0, 0, 4, 4); }
		private static function pt(tag:String):Point { log += tag; return new Point(1, 1); }
		private static function filter(tag:String):BlurFilter { log += tag; return new BlurFilter(2, 2, 1); }
		private static function mask(tag:String):BitmapData { log += tag; return bd; }
		private static function flag(tag:String):Boolean { log += tag; return true; }

		public static function run():void
		{
			log = "";
			target("T").applyFilter(src("S"), rect("R"), pt("P"), filter("F"));
			trace("applyFilter", log);
			log = "";
			target("T").copyPixels(src("S"), rect("R"), pt("P"), mask("M"), pt("A"), flag("G"));
			trace("copyPixels masked", log);
			log = "";
			target("T").copyPixels(src("S"), rect("R"), pt("P"), null, null, flag("G"));
			trace("copyPixels", log);
			log = "";
			target("T").copyPixels(src("S"), rect("R"), pt("P"), mask("M"));
			trace("copyPixels mask only", log);
		}
	}
}
