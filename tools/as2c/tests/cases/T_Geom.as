package
{
	import flash.geom.ColorTransform;
	import flash.geom.Matrix;
	import flash.geom.Point;
	import flash.geom.Rectangle;

	// flash.geom methods (flash/geom.c). Expected values: the Flash documentation (right / bottom edges
	// are outside a Rectangle; createBox scales, rotates, moves; color = c sets the offsets).
	public class T_Geom
	{
		public static function run():void
		{
			var a:Point = new Point(3, 4);
			var s:Point = a.add(new Point(1, 1));
			trace(a.length, s.x, s.y, a.subtract(new Point(1, 1)).x, Point.distance(a, new Point(0, 0)),
				Point.interpolate(new Point(10, 0), new Point(0, 0), 0.25).x, a.equals(new Point(3, 4)));
			a.normalize(10);
			trace(a.x, a.y);
			var p:Point = Point.polar(2, 0);
			trace(p.x, p.y);

			var r:Rectangle = new Rectangle(0, 0, 10, 10);
			var o:Rectangle = new Rectangle(5, 5, 10, 10);
			trace(r.intersects(o), r.intersection(o).width, r.union(o).width, r.containsPoint(new Point(10, 5)), r.containsPoint(new Point(9, 5)),
				r.containsRect(new Rectangle(1, 1, 2, 2)), new Rectangle().isEmpty(), r.isEmpty());
			r.inflate(1, 2);
			trace(r.x, r.y, r.width, r.height, r.right, r.bottom);
			r.left = 4;
			trace(r.x, r.width, r.equals(r.clone()));

			var m:Matrix = new Matrix();
			m.createBox(2, 2, 0, 10, 0);
			var t:Point = m.transformPoint(new Point(1, 1));
			trace(t.x, t.y);
			m.invert();
			var d:Point = m.deltaTransformPoint(new Point(2, 2));
			trace(m.a, m.tx, d.x, d.y);

			var c:ColorTransform = new ColorTransform();
			c.color = 0xFF8000;
			trace(c.redOffset, c.greenOffset, c.blueOffset, c.redMultiplier, c.color);
			var c2:ColorTransform = new ColorTransform(0.5, 1, 1, 1, 10);
			c2.concat(new ColorTransform(1, 1, 1, 1, 20));
			trace(c2.redMultiplier, c2.redOffset);
		}
	}
}
