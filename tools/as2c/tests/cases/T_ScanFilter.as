package
{
	import flash.display.BitmapData;
	import flash.filters.DisplacementMapFilter;
	import flash.geom.Point;
	import flash.geom.Rectangle;

	// Code scan 2026-11-27 KS-56: DisplacementMapFilter's "wrap" (the default) and "clamp" modes were not
	// there: a place moved outside the source gave a transparent pixel. A map of red 255 and scaleX 8 moves
	// every pixel 3 to the right (floor((255 - 128) * 8 / 256)).
	public class T_ScanFilter
	{
		private static function moved(mode:String):String
		{
			var src:BitmapData = new BitmapData(4, 1, true, 0);
			src.setPixel32(0, 0, 0xFFFF0000);
			src.setPixel32(1, 0, 0xFF00FF00);
			src.setPixel32(2, 0, 0xFF0000FF);
			src.setPixel32(3, 0, 0xFFFFFFFF);
			var map:BitmapData = new BitmapData(4, 1, false, 0xFF0000);
			var out:BitmapData = new BitmapData(4, 1, true, 0);
			out.applyFilter(src, src.rect, new Point(), new DisplacementMapFilter(map, new Point(), 1, 1, 8, 0, mode, 0x123456, 1));
			return out.getPixel32(0, 0).toString(16) + " " + out.getPixel32(1, 0).toString(16);
		}

		public static function run():void
		{
			trace(moved("wrap"));
			trace(moved("clamp"));
			trace(moved("ignore"));
			trace(moved("color"));
		}
	}
}
