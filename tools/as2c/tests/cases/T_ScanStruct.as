package
{
	import flash.geom.ColorTransform;
	import flash.geom.Matrix;
	import flash.geom.Point;
	import flash.geom.Rectangle;

	// Code scan 2026-11-27 KS-03: Point, Rectangle, Matrix and ColorTransform as a String or a Number. In C
	// they are value structs without a class header; as3_obj_str read their first number as a class
	// pointer (a crash), and p.toString() went to a dynamic call that does not exist.
	public class T_ScanStruct
	{
		public static function run():void
		{
			var p:Point = new Point(5, 6);
			var r:Rectangle = new Rectangle(1, 2, 3, 4);
			var m:Matrix = new Matrix();
			var ct:ColorTransform = new ColorTransform();
			trace(p.toString());
			trace("" + p);
			trace(String(p));
			trace(Number(p));
			trace(r.toString());
			trace("r=" + r);
			trace(m.toString());
			trace(String(m));
			trace(ct);
			var o:Object = p;
			trace(String(o));
			var or:Object = r;
			trace(or);
		}
	}
}
