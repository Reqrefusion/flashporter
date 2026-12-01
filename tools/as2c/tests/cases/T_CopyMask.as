package
{
	import flash.display.BitmapData;
	import flash.geom.Point;
	import flash.geom.Rectangle;

	// copyPixels with an alphaBitmapData (2026-11-22): the converter dropped the 4th and 5th
	// arguments, so the mask never applied (FlxFlectrum's bars, any masked copy). The alpha of each
	// copied pixel is multiplied by the mask's alpha at alphaPoint + its place in sourceRect.
	public class T_CopyMask
	{
		private static function a(bd:BitmapData, x:int):uint
		{
			return bd.getPixel32(x, 0) >>> 24;
		}

		private static function near(v:Number, want:Number):Boolean
		{
			return Math.abs(v - want) <= 2;
		}

		public static function run():void
		{
			var src:BitmapData = new BitmapData(4, 1, true, 0xFF112233);
			var mask:BitmapData = new BitmapData(4, 1, true, 0);
			mask.setPixel32(1, 0, 0xFF000000);
			mask.setPixel32(2, 0, 0x80000000);

			// no merge: the masked pixels replace the target's
			var dst:BitmapData = new BitmapData(4, 1, true, 0xFFFF0000);
			dst.copyPixels(src, src.rect, new Point(0, 0), mask, new Point(0, 0), false);
			trace(a(dst, 0), dst.getPixel32(1, 0).toString(16), near(a(dst, 2), 128), a(dst, 3));

			// alphaPoint moves the mask: pixel i takes mask pixel i + 1
			dst = new BitmapData(4, 1, true, 0xFFFF0000);
			dst.copyPixels(src, new Rectangle(0, 0, 3, 1), new Point(0, 0), mask, new Point(1, 0), false);
			trace(dst.getPixel32(0, 0).toString(16), near(a(dst, 1), 128), a(dst, 2), dst.getPixel32(3, 0).toString(16));

			// a variable that holds null: no mask, the plain copy
			var none:BitmapData = null;
			dst = new BitmapData(4, 1, true, 0);
			dst.copyPixels(src, src.rect, new Point(0, 0), none, null, false);
			trace(dst.getPixel32(0, 0).toString(16), dst.getPixel32(3, 0).toString(16));

			// mergeAlpha onto an opaque target: half of the source over blue
			dst = new BitmapData(4, 1, false, 0x0000FF);
			dst.copyPixels(src, src.rect, new Point(0, 0), mask, null, true);
			var p:uint = dst.getPixel32(2, 0);
			trace(dst.getPixel32(0, 0).toString(16), dst.getPixel32(1, 0).toString(16),
				p >>> 24, near((p >> 16) & 255, 8), near((p >> 8) & 255, 17), near(p & 255, 152));

			// DS-06: the target is its own mask, one pixel on: each pixel takes the alpha the target had
			// BEFORE the copy (128, then 255, 255), not the one this copy just wrote (128, 128, 128)
			var own:BitmapData = new BitmapData(4, 1, true, 0xFFFF0000);
			own.setPixel32(0, 0, 0x80FF0000);
			var green:BitmapData = new BitmapData(3, 1, true, 0xFF00FF00);
			own.copyPixels(green, green.rect, new Point(1, 0), own, new Point(0, 0), false);
			trace(near(a(own, 0), 128), near(a(own, 1), 128), a(own, 2), a(own, 3));
		}
	}
}
