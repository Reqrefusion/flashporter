// Arrays of mixed values across collections (as3gc.c AS3_GC_ANYS: an Array's items are followed by tag,
// objects and strings must stay alive, numbers are not pointers). The collector stress run collects at
// every allocation: an object only an Array holds would be freed and its fields read back wrong.
public class T_ArrayRefs
{
	public var name:String;
	public var kids:Array;

	public function T_ArrayRefs(name:String)
	{
		this.name = name;
		kids = [];
	}

	private static function make(depth:int, tag:String):T_ArrayRefs
	{
		var t:T_ArrayRefs = new T_ArrayRefs(tag + depth);
		if (depth > 0)
			for (var i:int = 0; i < 3; i++)
				t.kids.push(make(depth - 1, tag + i));
		return t;
	}

	private static function count(t:T_ArrayRefs):int
	{
		var n:int = 1;
		for each (var k:T_ArrayRefs in t.kids)
			n += count(k);
		return n;
	}

	public static function run():void
	{
		var mixed:Array = [];
		for (var i:int = 0; i < 400; i++) {
			if (i % 4 == 0) mixed.push(new T_ArrayRefs("o" + i));
			else if (i % 4 == 1) mixed.push("s" + i + "x");
			else if (i % 4 == 2) mixed.push(i * 1.5);
			else mixed.push([i, "in" + i, new T_ArrayRefs("deep" + i)]);
		}
		// garbage in between: nothing above may be lost
		var junk:Array = [];
		for (i = 0; i < 3000; i++)
			junk.push("junk" + i);
		junk = null;
		var sum:Number = 0, names:String = "";
		for (i = 0; i < mixed.length; i++) {
			var v:* = mixed[i];
			if (v is T_ArrayRefs) names += v.name.charAt(0);
			else if (v is String) sum += v.length;
			else if (v is Number) sum += v;
			else sum += v[0] + v[1].length + v[2].name.length;
		}
		trace(sum, names.length, names.substr(0, 5));
		var tree:T_ArrayRefs = make(5, "t");
		for (i = 0; i < 2000; i++)
			junk = [i, "x" + i];
		trace(count(tree), tree.kids[2].kids[1].kids[0].name);
		// sparse and shrinking arrays
		var sparse:Array = [];
		sparse[500] = new T_ArrayRefs("far");
		sparse.length = 501;
		var short:Array = [new T_ArrayRefs("a"), new T_ArrayRefs("b"), new T_ArrayRefs("c")];
		short.length = 1;
		short.push(new T_ArrayRefs("d"));
		for (i = 0; i < 1000; i++)
			junk = ["y" + i];
		trace(sparse[500].name, sparse[499] === undefined, short.length, short[0].name + short[1].name);
	}
}
