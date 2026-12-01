package
{
	import flash.display.BitmapData;
	import flash.geom.ColorTransform;
	import flash.geom.Matrix;
	import flash.geom.Point;
	import flash.geom.Rectangle;

	// BitmapData.draw with every blend mode, copyPixels with and without mergeAlpha, a clip rectangle
	// and colour offsets (2026-11-20: lighten, darken, difference, subtract, invert, alpha and erase
	// were drawn as "normal"; the GPU path ignored mergeAlpha, clipRect and colour offsets)
	public class T_BlendModes
	{
		private static function one(dst:uint, src:uint, mode:String, transparent:Boolean = false):String
		{
			var d:BitmapData = new BitmapData(1, 1, transparent, dst);
			var s:BitmapData = new BitmapData(1, 1, true, src);
			d.draw(s, null, null, mode);
			return d.getPixel32(0, 0).toString(16);
		}

		public static function run():void
		{
			var dst:uint = 0xFF804020, src:uint = 0xFF40C0FF;
			trace(one(dst, src, "lighten"), one(dst, src, "darken"), one(dst, src, "difference"));
			trace(one(dst, src, "subtract"), one(dst, src, "invert"), one(dst, src, "add"));
			trace(one(0x80804020, 0x80FFFFFF, "alpha", true), one(0x80804020, 0x80FFFFFF, "erase", true), one(dst, 0x80FFFFFF, "alpha"));

			var a:BitmapData = new BitmapData(2, 1, true, 0xFF0000FF);
			var t:BitmapData = new BitmapData(2, 1, true, 0x00FF0000);
			a.copyPixels(t, new Rectangle(0, 0, 1, 1), new Point(0, 0), null, null, false);
			a.copyPixels(t, new Rectangle(0, 0, 1, 1), new Point(1, 0), null, null, true);
			trace(a.getPixel32(0, 0).toString(16), a.getPixel32(1, 0).toString(16));

			var c:BitmapData = new BitmapData(4, 4, false, 0xFF000000);
			var red:BitmapData = new BitmapData(4, 4, false, 0xFFFF0000);
			c.draw(red, null, null, null, new Rectangle(0, 0, 2, 2));
			trace(c.getPixel32(1, 1).toString(16), c.getPixel32(3, 3).toString(16));

			var o:BitmapData = new BitmapData(1, 1, false, 0xFF000000);
			o.draw(new BitmapData(1, 1, false, 0xFF000000), new Matrix(), new ColorTransform(1, 1, 1, 1, 10, 20, 0, 0));
			trace(o.getPixel32(0, 0).toString(16));
		}
	}
}
