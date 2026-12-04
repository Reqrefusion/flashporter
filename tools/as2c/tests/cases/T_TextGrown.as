package
{
	import flash.display.BitmapData;
	import flash.display.Sprite;
	import flash.geom.Matrix;
	import flash.text.TextField;
	import flash.text.TextFormat;

	// 2026-12-04 (flash/text.c TextRender_drawText): an enlarged text has no holes. One pixel of the target was set
	// for each pixel of a glyph: at scale 2 a grid of dots (the "loaded 100%" of Fear Less!'s preloader).
	public class T_TextGrown
	{
		// how many pixels of `big` are not what `small` has at their place, with the matrix (a b c d) round (tx, ty)
		private static function wrong(small:BitmapData, big:BitmapData, m:Matrix):int
		{
			var back:Matrix = m.clone(), n:int = 0;
			back.invert();
			for (var y:int = 0; y < big.height; y++)
				for (var x:int = 0; x < big.width; x++)
				{
					var px:int = Math.floor(back.a * (x + 0.5) + back.c * (y + 0.5) + back.tx);
					var py:int = Math.floor(back.b * (x + 0.5) + back.d * (y + 0.5) + back.ty);
					var want:uint = px >= 0 && py >= 0 && px < small.width && py < small.height ? small.getPixel32(px, py) : 0;
					if (big.getPixel32(x, y) != want)
						n++;
				}
			return n;
		}

		private static function ink(b:BitmapData):int
		{
			var n:int = 0;
			for (var i:int = 0; i < b.width * b.height; i++)
				if (b.getPixel32(i % b.width, i / b.width) >>> 24 != 0)
					n++;
			return n;
		}

		public static function run():void
		{
			var t:TextField = new TextField();
			t.defaultTextFormat = new TextFormat("system", 8, 0xF4F4DB);
			t.width = 60;
			t.text = "Wait 1%";
			var small:BitmapData = new BitmapData(64, 20, true, 0);
			small.draw(t);
			trace(ink(small) > 50); // true
			for each (var m:Matrix in [new Matrix(2, 0, 0, 2, 0, 0), new Matrix(3, 0, 0, 3, 5, 1), new Matrix(0, 2, -2, 0, 40, 0), new Matrix(-2, 0, 0, 2, 128, 0)])
			{
				var big:BitmapData = new BitmapData(200, 130, true, 0);
				big.draw(t, m);
				trace(wrong(small, big, m), ink(big) == ink(small) * Math.abs(m.a * m.d - m.b * m.c)); // 0 true
			}
			// the same through the scale of the sprite it is in
			var s:Sprite = new Sprite(), of:Sprite = new Sprite();
			of.scaleX = of.scaleY = 2;
			of.addChild(t);
			s.addChild(of);
			var c:BitmapData = new BitmapData(200, 130, true, 0);
			c.draw(s);
			trace(wrong(small, c, new Matrix(2, 0, 0, 2, 0, 0))); // 0
		}
	}
}
