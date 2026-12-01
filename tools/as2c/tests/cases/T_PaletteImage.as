package
{
	import flash.display.Bitmap;
	import flash.display.BitmapData;
	import flash.geom.Point;
	import flash.geom.Rectangle;

	// An embedded picture of 256 colours or fewer is converted to a palette and a byte a pixel (tools/port.py)
	// and loaded so (flash.c embed_packed): its 32-bit pixels are made only when needed. Snailiad's sprite
	// sheets were 32-bit, packed when idle and unpacked whole for every frame copied from them, until the
	// 3DS ran out of memory (2026-11-23). Every way a game uses a picture must give the same pixels.
	public class T_PaletteImage
	{
		[Embed(source = "pics/pal.png")] public static var PalPic:Class;   // 5 colours, 64x32
		[Embed(source = "pics/many.png")] public static var ManyPic:Class; // 400 colours: stays 32-bit

		private static function hex(v:uint):String
		{
			var s:String = v.toString(16).toUpperCase();
			while (s.length < 8)
				s = "0" + s;
			return s;
		}

		public static function run():void
		{
			var bd:BitmapData = (new PalPic() as Bitmap).bitmapData;
			trace(bd.width, bd.height, hex(bd.getPixel32(0, 0)), hex(bd.getPixel32(4, 0)), hex(bd.getPixel32(8, 0)),
				hex(bd.getPixel32(12, 0)), hex(bd.getPixel32(16, 0)), hex(bd.getPixel32(63, 31)));
			// a part copied out of it (Flixel's calcFrame)
			var part:BitmapData = new BitmapData(8, 8, true, 0);
			part.copyPixels(bd, new Rectangle(4, 2, 8, 8), new Point(0, 0));
			trace(hex(part.getPixel32(0, 0)), hex(part.getPixel32(7, 0)), hex(part.getPixel32(0, 7)), hex(part.getPixel32(7, 7)));
			// copied into a bitmap that already has pixels, merging alpha
			var bg:BitmapData = new BitmapData(8, 8, true, 0xFF000080);
			bg.copyPixels(bd, new Rectangle(4, 2, 8, 8), new Point(0, 0), null, null, true);
			trace(hex(bg.getPixel32(0, 0)), hex(bg.getPixel32(7, 7)));
			// drawn whole
			var whole:BitmapData = new BitmapData(64, 32, true, 0);
			whole.draw(bd);
			trace(hex(whole.getPixel32(8, 0)), hex(whole.getPixel32(63, 31)));
			// written: its own pixels from then on; a second copy of the picture is not changed
			bd.setPixel32(1, 1, 0xFF123456);
			trace(hex(bd.getPixel32(1, 1)), hex(bd.getPixel32(4, 0)));
			var again:BitmapData = (new PalPic() as Bitmap).bitmapData;
			trace(hex(again.getPixel32(1, 1)), hex(again.getPixel32(4, 0)));
			// cloned
			var c:BitmapData = again.clone();
			trace(hex(c.getPixel32(8, 0)), hex(c.getPixel32(12, 3)));
			// the picture with more colours
			var many:BitmapData = (new ManyPic() as Bitmap).bitmapData;
			trace(many.width, hex(many.getPixel32(19, 19)), hex(many.getPixel32(3, 5)));
		}
	}
}
