package
{
	import flash.geom.Rectangle;

	// `a[i] = new Rectangle(x, y, w, h)` keeps small whole-number rectangles in the Array item itself
	// (as3rt.h ANYBOX_T_RECT_IN): Flixel's FlxTilemap has one Rectangle per tile (Snailiad: 248 000, 11 MB
	// on the 3DS, 2026-11-22). The Array must still hold one Rectangle object per item, as in Flash.
	public class T_RectInArray
	{
		public static function run():void
		{
			var a:Array = new Array(6);
			a[0] = new Rectangle(16, 32, 8, 8);
			a[1] = new Rectangle(8191, 16383, 1023, 1023);
			a[2] = new Rectangle(-1, 0, 8, 8);        // negative: an object as before
			a[3] = new Rectangle(0.5, 0, 8, 8);       // a fraction: an object
			a[4] = new Rectangle(8192, 0, 8, 8);      // too large: an object
			for (var k:int = 0; k < 5; k++) {
				var q:Rectangle = a[k] as Rectangle;
				trace(q.x, q.y, q.width, q.height);
			}
			trace(a[5]);
			// the same object every time, and a change stays
			var r:Rectangle = a[0] as Rectangle;
			trace(r == a[0], a[0] === a[0]);
			r.x = 100;
			trace(a[0].x, (a[0] as Rectangle).width);
			// a copy of the Array holds the same objects
			a[5] = new Rectangle(1, 2, 3, 4);
			var b:Array = a.slice();
			trace(b[5] === a[5], b.length);
			// sorted by width: the items are the rectangles
			var c:Array = [];
			for (var i:int = 0; i < 5; i++)
				c[i] = new Rectangle(i, 0, 10 - i, 1);
			var first:Rectangle = c[4];
			c.sortOn("width", Array.NUMERIC);
			trace(c[0].width, c[4].width, c[0] === first);
			// an item put back, a length, indexOf, join
			c[2] = null;
			trace(c[2], c.length, c.indexOf(first), [new Rectangle(1, 1, 1, 1)].length);
			var d:Array = [];
			d[3] = new Rectangle(7, 7, 7, 7);
			trace(d.length, d[0], (d[3] as Rectangle).bottom);
			// the object, the index, then the numbers, in source order (the slot form again, audit 2026-11-26)
			var n:int = 0;
			var e:Array = [];
			e[n++] = new Rectangle(n, n * 2, n++, 1);
			trace(e.length, e[0].x, e[0].y, e[0].width, n);
		}
	}
}
