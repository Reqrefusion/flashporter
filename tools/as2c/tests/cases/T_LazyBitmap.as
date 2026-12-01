package
{
	import flash.display.BitmapData;
	import flash.geom.ColorTransform;
	import flash.geom.Matrix;
	import flash.geom.Point;
	import flash.geom.Rectangle;

	// A new bitmap has no pixels until they are used, and a bitmap of one colour stays without pixels
	// through a whole fillRect, a whole colorTransform and a copy from another such bitmap (flash.h
	// BitmapData_lazyPixels, 2026-11-22: Snailiad's never-used and one-colour bitmaps, 17 MB, did not fit
	// on the 3DS). Every way of reading it must still see its colour, and every partial write must keep
	// the rest of it.
	public class T_LazyBitmap
	{
		public static function run():void
		{
			// a new bitmap reads as its fill colour; outside it is 0
			var a:BitmapData = new BitmapData(4, 3, true, 0x80FF0000);
			trace(a.getPixel32(0, 0).toString(16), a.getPixel32(3, 2).toString(16), a.getPixel32(4, 0));
			// an opaque bitmap: its colour, and a fill's, are opaque
			var o:BitmapData = new BitmapData(2, 2, false, 0x123456);
			trace(o.getPixel32(1, 1).toString(16));
			o.fillRect(o.rect, 0x00ABCDEF);
			trace(o.getPixel32(0, 0).toString(16));
			// a fill of a part: the rest keeps the old colour
			a.fillRect(new Rectangle(1, 1, 2, 1), 0xFF00FF00);
			trace(a.getPixel32(0, 0).toString(16), a.getPixel32(1, 1).toString(16), a.getPixel32(3, 1).toString(16));
			// a whole colour transform: the same as on a bitmap that has its pixels
			var ct:ColorTransform = new ColorTransform(0.5, 1, 1, 1, 0, 0, 10, 0);
			var c1:BitmapData = new BitmapData(3, 3, true, 0xFF804020);
			var c2:BitmapData = new BitmapData(3, 3, true, 0xFF804020);
			c2.setPixel32(2, 2, 0xFF804020);
			c1.colorTransform(c1.rect, ct);
			c2.colorTransform(c2.rect, ct);
			trace(c1.getPixel32(1, 1).toString(16), c1.getPixel32(1, 1) == c2.getPixel32(1, 1));
			// a fade: two transforms one after the other (Flixel's FlxFade)
			var f:BitmapData = new BitmapData(2, 2, false, 0x808080);
			f.colorTransform(f.rect, new ColorTransform(0.5, 0.5, 0.5));
			f.colorTransform(f.rect, new ColorTransform(0.5, 0.5, 0.5));
			trace(f.getPixel(0, 0).toString(16));
			// a copy from a one-colour bitmap: the part of the rectangle inside the source, nothing else
			var s:BitmapData = new BitmapData(2, 2, true, 0xFF0000FF);
			var d:BitmapData = new BitmapData(10, 10, true, 0);
			d.copyPixels(s, new Rectangle(-1, -1, 3, 3), new Point(5, 5));
			trace(d.getPixel32(5, 5), d.getPixel32(6, 6).toString(16), d.getPixel32(7, 7).toString(16), d.getPixel32(8, 8));
			// a transparent one with mergeAlpha changes nothing; without it, it replaces
			var clear:BitmapData = new BitmapData(2, 2, true, 0);
			d.copyPixels(clear, clear.rect, new Point(6, 6), null, null, true);
			trace(d.getPixel32(6, 6).toString(16));
			d.copyPixels(clear, clear.rect, new Point(6, 6));
			trace(d.getPixel32(6, 6), d.getPixel32(7, 7));
			// the same copy again after the source changed colour (Flixel's calcFrame each frame)
			var src:BitmapData = new BitmapData(4, 4, true, 0xFFFF0000);
			var frame:BitmapData = new BitmapData(4, 4, true, 0);
			frame.copyPixels(src, src.rect, new Point());
			src.fillRect(src.rect, 0xFF00FF00);
			frame.copyPixels(src, src.rect, new Point());
			trace(frame.getPixel32(2, 2).toString(16));
			// a clone is its own bitmap
			var k:BitmapData = src.clone();
			k.fillRect(new Rectangle(0, 0, 1, 1), 0xFF000000);
			trace(k.getPixel32(0, 0).toString(16), k.getPixel32(1, 1).toString(16), src.getPixel32(0, 0).toString(16));
			// drawn into another bitmap
			var big:BitmapData = new BitmapData(4, 4, true, 0);
			big.draw(new BitmapData(2, 2, true, 0xFFFFFF00), new Matrix(1, 0, 0, 1, 1, 1));
			trace(big.getPixel32(0, 0), big.getPixel32(1, 1).toString(16), big.getPixel32(2, 2).toString(16), big.getPixel32(3, 3));
		}
	}
}
