package
{
	import flash.display.BitmapData;
	import flash.geom.Point;
	import flash.geom.Rectangle;

	// BitmapData.copyPixels cuts the destination point toward ZERO (int()), and Flixel adds
	// +-0.0000001 away from zero to every point it draws at (FlxObject.getScreenXY, FlxTilemap.draw).
	// A map at x = 0 is drawn at 0, not at -1 (the engine used floor(): tilemapdemo's map was
	// 1 px up and left, its corner tiles cut).
	public class T_Pixels
	{
		public static function run():void
		{
			var red:BitmapData = new BitmapData(1, 1, true, 0xFFFF0000);
			var one:Rectangle = new Rectangle(0, 0, 1, 1);
			var dst:BitmapData = new BitmapData(4, 4, true, 0);
			dst.copyPixels(red, one, new Point(-0.0000001, -0.0000001), null, null, true);
			trace(dst.getPixel32(0, 0) == 0xFFFF0000);
			dst = new BitmapData(4, 4, true, 0);
			dst.copyPixels(red, one, new Point(2.9999999, 1.0000001), null, null, true);
			trace(dst.getPixel32(2, 1) == 0xFFFF0000, dst.getPixel32(3, 1) == 0);
			dst = new BitmapData(4, 4, true, 0);
			dst.copyPixels(red, one, new Point(1.7, 2.2), null, null, true);
			trace(dst.getPixel32(1, 2) == 0xFFFF0000);
		}
	}
}
