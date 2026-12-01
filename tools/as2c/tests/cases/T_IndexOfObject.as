package
{
	import flash.geom.Point;
	import flash.geom.Rectangle;

	// 2026-11-26 (as3rt.c list_find_object): indexOf of an object compares the items' boxed bits. The same
	// answers as before for objects, class values, functions, points, rectangles kept in their item, a
	// list of small numbers, Vectors and a start index; other values are searched as before.
	public class T_IndexOfObject
	{
		public var id:int;

		public function T_IndexOfObject(id:int = 0)
		{
			this.id = id;
		}

		private function m():int
		{
			return id;
		}

		public static function run():void
		{
			var a:T_IndexOfObject = new T_IndexOfObject(1), b:T_IndexOfObject = new T_IndexOfObject(2);
			var list:Array = [1, "x", a, null, b, a];
			trace("objects", list.indexOf(a), list.indexOf(b), list.indexOf(new T_IndexOfObject(1)), list.lastIndexOf(a), list.indexOf(a, 3), list.indexOf(b, 5), list.indexOf(a, -1));
			trace("values", list.indexOf(1), list.indexOf("x"), list.indexOf(null), list.indexOf(undefined));
			var numbers:Array = [1, 2, 3];
			trace("numbers", numbers.indexOf(a), numbers.indexOf(2));
			var classes:Array = [Point, T_IndexOfObject, Rectangle];
			trace("classes", classes.indexOf(T_IndexOfObject), classes.indexOf(Rectangle), classes.indexOf(String));
			var f:Function = a.m;
			var fs:Array = [b.m, f];
			trace("functions", fs.indexOf(f), fs.indexOf(T_IndexOfObject.run));
			var p:Point = new Point(1, 2);
			var pts:Array = [new Point(1, 2), p];
			trace("points", pts.indexOf(p), pts.indexOf(new Point(1, 2)));
			var rects:Array = [];
			rects[0] = new Rectangle(1, 2, 3, 4);
			rects[1] = new Rectangle(5, 6, 7, 8);
			var r:Rectangle = rects[1];
			trace("rects", rects.indexOf(r), rects.indexOf(new Rectangle(1, 2, 3, 4)), rects.indexOf(rects[0]));
			var v:Vector.<T_IndexOfObject> = new Vector.<T_IndexOfObject>();
			v.push(b);
			v.push(a);
			trace("vector", v.indexOf(a), v.indexOf(b), v.indexOf(null));
			var group:Array = [];
			for (var i:int = 0; i < 2000; i++) {
				var o:T_IndexOfObject = new T_IndexOfObject(i);
				if (group.indexOf(o) < 0)
					group.push(o);
			}
			trace("group", group.length, group.indexOf(group[1999]), (group[group.indexOf(group[1234])] as T_IndexOfObject).id);
		}
	}
}
