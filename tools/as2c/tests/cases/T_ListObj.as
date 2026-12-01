package
{
	// An Array item read as an object (2026-11-26, as3rt.h List_getObj): the pointer straight from the
	// item when it is an object; every other item (null, undefined, a number, a string, a hole, past the
	// end, a list of small numbers) reads as before.
	public class T_ListObj
	{
		public var name:String;

		public function T_ListObj(name:String = "?")
		{
			this.name = name;
		}

		private static function show(o:T_ListObj):String
		{
			return o == null ? "null" : o.name;
		}

		public static function run():void
		{
			var a:Array = [new T_ListObj("a"), null, undefined, 3, "s", new T_ListObj("b")];
			a[8] = new T_ListObj("c");
			var line:Array = [];
			for (var i:int = 0; i < 10; i++) {
				var o:T_ListObj = a[i] as T_ListObj;
				line.push(show(o));
			}
			trace("as", line.join(","));
			line = [];
			var objects:Array = [0, 1, 2, 5, 6, 8, 9];
			for (var j:int = 0; j < objects.length; j++) {
				var p:T_ListObj = a[objects[j]];
				line.push(show(p));
			}
			trace("typed", line.join(","));
			var k:int = 0;
			var q:T_ListObj = a[k++] as T_ListObj;
			trace("ordered", show(q), k, show(a[k + 4] as T_ListObj));
			var small:Array = [1, 2, 3];
			trace("numbers", show(small[1] as T_ListObj), show(small[5] as T_ListObj));
			var v:Vector.<T_ListObj> = new Vector.<T_ListObj>();
			v.push(new T_ListObj("v0"));
			v.push(null);
			trace("vector", show(v[0]), show(v[1]));
			var other:Array = [new Object(), new T_ListObj("d")];
			trace("other class", show(other[0] as T_ListObj), show(other[1] as T_ListObj));
		}
	}
}
