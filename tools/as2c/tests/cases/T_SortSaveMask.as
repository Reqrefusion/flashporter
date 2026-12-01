package
{
	import flash.display.BitmapData;
	import flash.display.Sprite;
	import flash.geom.Rectangle;
	import flash.net.SharedObject;

	// 2026-11-22: SharedObject.flush() said "flushed" when the file could not be written; Array.sort
	// kept its settings in globals (a sort inside a compare function broke the outer sort), cut a
	// compare result to int (0.5 was "equal"), changed the Array for RETURNINDEXEDARRAY / a failed
	// UNIQUESORT; mask and scrollRect clipped nothing (and the mask object was drawn).
	public class T_SortSaveMask
	{
		private static function hex(bd:BitmapData, x:int, y:int):String
		{
			return bd.getPixel32(x, y).toString(16);
		}

		public static function run():void
		{
			// SharedObject: the test folder has a FOLDER named as2c_flushfail.sol (run_tests.py data_dir)
			var ok:SharedObject = SharedObject.getLocal("as2c_flushok");
			ok.data.n = 1;
			trace(ok.flush());
			var bad:SharedObject = SharedObject.getLocal("as2c_flushfail");
			bad.data.n = 2;
			try {
				trace(bad.flush());
			} catch (e:Error) {
				trace("Error", e.errorID);
			}

			// Array.sort
			var inner:Array = [5, 9, 1];
			var outer:Array = [3, 1, 2];
			outer.sort(function(a:Number, b:Number):Number {
				inner.sort(Array.NUMERIC | Array.DESCENDING);
				return a - b;
			});
			trace(outer.join(","), inner.join(","));
			var frac:Array = [0.3, 0.1, 0.2];
			frac.sort(function(a:Number, b:Number):Number { return a - b; });
			trace(frac.join(","));
			var letters:Array = ["c", "a", "b"];
			var idx:Array = letters.sort(Array.RETURNINDEXEDARRAY);
			trace(idx.join(","), letters.join(","));
			var dup:Array = [2, 1, 2];
			var u:* = dup.sort(Array.UNIQUESORT | Array.NUMERIC);
			trace(u is Array, dup.join(","));
			var uniq:Array = [3, 1, 2];
			trace((uniq.sort(Array.UNIQUESORT | Array.NUMERIC) as Array).join(","));
			trace(["b", "a", "C"].sort().join(","), ["b", "a", "C"].sort(Array.CASEINSENSITIVE).join(","));

			// scrollRect: a 5x4 window from (10, 0) of a picture (left half blue, right half green)
			var p:Sprite = new Sprite();
			var c:Sprite = new Sprite();
			c.graphics.beginFill(0x0000FF);
			c.graphics.drawRect(0, 0, 10, 20);
			c.graphics.endFill();
			c.graphics.beginFill(0x00FF00);
			c.graphics.drawRect(10, 0, 10, 20);
			c.graphics.endFill();
			c.x = 2;
			c.y = 3;
			c.scrollRect = new Rectangle(10, 0, 5, 4);
			p.addChild(c);
			var out:BitmapData = new BitmapData(30, 30, true, 0);
			out.draw(p);
			trace(hex(out, 2, 3), hex(out, 6, 6), hex(out, 7, 3), hex(out, 2, 7), hex(out, 1, 3), hex(out, 12, 3));

			// mask: a yellow 20x20 square shown only where a 4x4 square of the mask is
			var p2:Sprite = new Sprite();
			var yellow:Sprite = new Sprite();
			yellow.graphics.beginFill(0xFFFF00);
			yellow.graphics.drawRect(0, 0, 20, 20);
			yellow.graphics.endFill();
			var m:Sprite = new Sprite();
			m.graphics.beginFill(0xFF0000);
			m.graphics.drawRect(5, 5, 4, 4);
			m.graphics.endFill();
			p2.addChild(yellow);
			p2.addChild(m);
			yellow.mask = m;
			var out2:BitmapData = new BitmapData(30, 30, true, 0);
			out2.draw(p2);
			trace(hex(out2, 6, 6), hex(out2, 5, 5), hex(out2, 2, 2), hex(out2, 12, 12), yellow.mask == m);
			yellow.mask = null;
			out2.fillRect(out2.rect, 0);
			out2.draw(p2);
			trace(hex(out2, 2, 2), hex(out2, 6, 6));
		}
	}
}
