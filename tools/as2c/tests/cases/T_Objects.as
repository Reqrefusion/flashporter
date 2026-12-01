package
{
	// Object as a dictionary, untyped (*) values, computed member names.
	public class T_Objects
	{
		public static function run():void
		{
			var o:Object = {a: 1, b: "two"};
			trace(o.a, o["b"], o.c);
			o.c = 3;
			trace(o.hasOwnProperty("c"), o.hasOwnProperty("d"));
			delete o.c;
			trace(o.hasOwnProperty("c"));
			var keys:Array = [];
			for (var k:String in o) keys.push(k);
			keys.sort();
			trace(keys);
			var nested:Object = {x: {y: {z: 5}}};
			nested.x.y.z += 1;
			trace(nested.x.y.z);
			var d:* = o;
			trace(d.a + 1);
			var name:String = "b";
			trace(o[name]);
			o[name] = "deux";
			trace(o.b);
			var count:Object = {};
			count["k"] = 0;
			count["k"]++;
			count["k"] += 2;
			trace(count.k);
			trace(o.missing == null, o.missing === undefined);
			var empty:Object = null;
			trace(empty == null);
			var list:* = [1, 2];
			trace(list.length, list[1]);
			var str:* = "hey";
			trace(str.length, str.toUpperCase());
		}
	}
}
