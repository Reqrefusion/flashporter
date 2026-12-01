package
{
	import flash.display.BitmapData;
	import flash.geom.Matrix;
	import flash.geom.Point;
	import flash.geom.Rectangle;

	// The picture audit (AS2C_3DS_GORUNTU_AUDIT_2026-11-25.md): GFX-01 a copy within one bitmap, GFX-05 a
	// smoothed 2x scale stays inside 2x2, GFX-06 a clip that cuts nothing changes nothing.
	public class T_AuditGfx
	{
		public static function run():void
		{
			var b:BitmapData = new BitmapData(1, 4, true, 0);
			for (var i:int = 0; i < 4; i++)
				b.setPixel32(0, i, 0xFF000000 | (i + 1));
			b.copyPixels(b, new Rectangle(0, 0, 1, 3), new Point(0, 1));
			trace("01", b.getPixel32(0, 0) & 255, b.getPixel32(0, 1) & 255, b.getPixel32(0, 2) & 255, b.getPixel32(0, 3) & 255);
			var r:BitmapData = new BitmapData(4, 1, true, 0);
			for (i = 0; i < 4; i++)
				r.setPixel32(i, 0, 0xFF000000 | (i + 1));
			r.copyPixels(r, new Rectangle(0, 0, 3, 1), new Point(1, 0));
			trace("01", r.getPixel32(0, 0) & 255, r.getPixel32(1, 0) & 255, r.getPixel32(2, 0) & 255, r.getPixel32(3, 0) & 255);

			var one:BitmapData = new BitmapData(1, 1, false, 0xFF0000);
			var big:BitmapData = new BitmapData(4, 4, true, 0);
			big.draw(one, new Matrix(2, 0, 0, 2, 0, 0), null, null, null, true);
			var painted:int = 0;
			for (var y:int = 0; y < 4; y++)
				for (var x:int = 0; x < 4; x++)
					if (big.getPixel32(x, y) != 0)
						painted++;
			trace("05", painted, big.getPixel32(2, 2).toString(16));

			var two:BitmapData = new BitmapData(2, 1, false, 0xFF0000);
			two.setPixel(1, 0, 0x00FF00);
			var d1:BitmapData = new BitmapData(3, 1, true, 0);
			var d2:BitmapData = new BitmapData(3, 1, true, 0);
			d1.draw(two, new Matrix(1, 0, 0, 1, 0.5, 0), null, null, null, true);
			d2.draw(two, new Matrix(1, 0, 0, 1, 0.5, 0), null, null, new Rectangle(0, 0, 3, 1), true);
			trace("06", d1.getPixel32(1, 0) == d2.getPixel32(1, 0), d1.getPixel32(0, 0) == d2.getPixel32(0, 0));
		}
	}
}
