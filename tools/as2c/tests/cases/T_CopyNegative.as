package
{
	import flash.display.BitmapData;
	import flash.geom.Matrix;
	import flash.geom.Point;
	import flash.geom.Rectangle;

	// 2026-11-27: Robot Wants Kitty's title scrolls its tilemap to the left; the top-left tile, drawn first with
	// copyPixels at a negative x, was missing while it was partly on the screen. A tile copied partly off the
	// left edge must show its right part, first or not, at y = 0 or lower.
	public class T_CopyNegative
	{
		public static function run():void
		{
			var sheet:BitmapData = new BitmapData(32, 16, true, 0);
			for (var y:int = 0; y < 16; y++)
				for (var x:int = 0; x < 32; x++)
					sheet.setPixel32(x, y, 0xFF000000 | (x << 8) | y); // green = x, blue = y
			var tile:Rectangle = new Rectangle(16, 0, 16, 16);
			for (var dx:int = -15; dx <= 0; dx += 5) {
				var buffer:BitmapData = new BitmapData(48, 32, false, 0xFF000000);
				buffer.copyPixels(sheet, tile, new Point(dx, 0), null, null, true);   // first: top-left
				buffer.copyPixels(sheet, tile, new Point(dx + 16, 0), null, null, true);
				buffer.copyPixels(sheet, tile, new Point(dx, 16), null, null, true);  // the row below
				var a:uint = buffer.getPixel32(0, 0), b:uint = buffer.getPixel32(0, 16), c:uint = buffer.getPixel32(-dx, 5);
				trace(dx, (a >> 8) & 255, a & 255, (b >> 8) & 255, b & 255, (c >> 8) & 255, c & 255);
			}
			// the same with draw() and a translation (the GPU's software player draws each command so)
			var part:BitmapData = new BitmapData(16, 16, true, 0);
			part.copyPixels(sheet, tile, new Point(0, 0));
			for (dx = -15; dx <= 0; dx += 5) {
				var into:BitmapData = new BitmapData(48, 32, false, 0xFF000000);
				into.draw(part, new Matrix(1, 0, 0, 1, dx, 0));
				into.draw(part, new Matrix(1, 0, 0, 1, dx, 16));
				var d0:uint = into.getPixel32(0, 0), d1:uint = into.getPixel32(0, 16);
				trace("draw", dx, (d0 >> 8) & 255, d0 & 255, (d1 >> 8) & 255, d1 & 255);
			}
		}
	}
}
