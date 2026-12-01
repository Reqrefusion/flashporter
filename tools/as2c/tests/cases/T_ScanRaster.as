package
{
	import flash.display.BitmapData;
	import flash.display.GradientType;
	import flash.display.Shape;
	import flash.geom.Matrix;
	import flash.geom.Point;
	import flash.geom.Rectangle;

	// Code scan 2026-11-27 KS-51: the scan line fills of flash/raster.c (an aligned bitmap fill, a
	// gradient) wrote a bitmap's pixel rows before BITMAP_WRITTEN. A bitmap whose block a view shares
	// (copy on write, flash.h) was written in place: the view saw the new pixels.
	public class T_ScanRaster
	{
		public static function run():void
		{
			var sheet:BitmapData = new BitmapData(4, 2, true, 0xFFFF0000);
			sheet.setPixel32(3, 1, 0xFF123456); // its pixels made (a bitmap of one colour is copied as that colour, not viewed)
			var frame:BitmapData = new BitmapData(2, 2, true, 0);
			frame.copyPixels(sheet, new Rectangle(0, 0, 2, 2), new Point());
			var tex:BitmapData = new BitmapData(2, 2, false, 0xFF0000FF);
			var s:Shape = new Shape();
			s.graphics.beginBitmapFill(tex);
			s.graphics.drawRect(0, 0, 4, 2);
			s.graphics.endFill();
			sheet.draw(s);
			trace(frame.getPixel32(0, 0).toString(16), sheet.getPixel32(0, 0).toString(16));

			var sheet2:BitmapData = new BitmapData(4, 2, true, 0xFF00FF00);
			sheet2.setPixel32(3, 1, 0xFF123456); // its pixels made (a bitmap of one colour is copied as that colour, not viewed)
			var frame2:BitmapData = new BitmapData(2, 2, true, 0);
			frame2.copyPixels(sheet2, new Rectangle(0, 0, 2, 2), new Point());
			var g:Shape = new Shape();
			var m:Matrix = new Matrix();
			m.createGradientBox(4, 2);
			g.graphics.beginGradientFill(GradientType.LINEAR, [0x000000, 0x000000], [0.5, 0.5], [0, 255], m);
			g.graphics.drawRect(0, 0, 4, 2);
			g.graphics.endFill();
			sheet2.draw(g);
			trace(frame2.getPixel32(0, 0).toString(16), sheet2.getPixel32(0, 0) != 0xFF00FF00);

			// KS-54: a gradient matrix of NaN: the gradient position was NaN, and (int32_t)NaN read the colour
			// ramp far outside its 256 entries (ASan). Drawn without a crash (the colour is not checked)
			var n:Shape = new Shape();
			n.graphics.beginGradientFill(GradientType.LINEAR, [0xFF0000, 0x0000FF], [1, 1], [0, 255], new Matrix(NaN, 0, 0, NaN, NaN, NaN));
			n.graphics.drawRect(0, 0, 4, 2);
			n.graphics.endFill();
			var nb:BitmapData = new BitmapData(4, 2, false, 0);
			nb.draw(n);
			trace("drawn");
		}
	}
}
