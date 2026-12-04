package
{
	import flash.geom.Rectangle;

	// 2026-12-04: a.push(new Rectangle(...)) keeps the four numbers in the item until it is read (emit.py push_rect)
	public class T_PushRect
	{
		private static var made:int = 0;

		private static function n():int
		{
			return ++made;
		}

		public static function run():void
		{
			var a:Array = [], i:int, r:Rectangle;
			for (i = 0; i < 6; i++)
			{
				if (i % 3 == 1)
				{
					a.push(null);
				}
				else
				{
					a.push(new Rectangle(i * 16, 2, 16, 16));
				}
			}
			a.push(new Rectangle(-1, 0.5, 5000, 3));
			a.push(new Rectangle(n(), n(), n(), n()));
			a.push(new Rectangle());
			trace(a.length, a[0], a[1], a[3], a[6], a[7], a[8]);
			r = a[3];
			r.x = 7;
			trace(a[3].x, a[3] == r, a[0] == a[2], a.indexOf(r));
			var v:Vector.<Rectangle> = new Vector.<Rectangle>();
			v.push(new Rectangle(1, 2, 3, 4));
			trace(v.length, v[0].bottom);
			var numbers:Array = [1, 2];
			numbers.push(new Rectangle(1, 1, 1, 1));
			trace(numbers.join("|"), numbers.push(new Rectangle(2, 2, 2, 2)), numbers[3].right);
			// the sides of a Rectangle of no known type
			var any:* = new Rectangle(10, 20, 30, 40);
			trace(any.left, any.top, any.right, any.bottom);
			any.left = 5;
			any.bottom = 100;
			trace(any);
			any.right = 50;
			any.top = 0;
			trace(any);
		}
	}
}
