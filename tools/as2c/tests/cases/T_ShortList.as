package
{
	// A short list of a known size ([x], new Array(3)) keeps its items inside its own block (as3rt.c
	// list_new_with, 2026-11-22: Snailiad's 137 000 one-item mini map lists were as many more blocks for
	// every collection). Its objects must stay alive through collections (the block is scanned word by
	// word), and growing, shifting and sorting it must move the items out correctly.
	public class T_ShortList
	{
		public static function run():void
		{
			var keep:Array = [];
			for (var i:int = 0; i < 2000; i++)
				keep.push([{v: i}]);
			var sum:int = 0;
			for (i = 0; i < keep.length; i++)
				sum += keep[i][0].v;
			trace(keep.length, sum);
			var a:Array = [{k: "a"}, "s", 2.5, null];
			a.push({k: "b"}, {k: "c"}); // past the 4 kept inside
			trace(a.length, a[0].k, a[1], a[2], a[3], a[4].k, a[5].k);
			var b:Array = [3, 1, 2];
			b.unshift(0);
			b.sort();
			trace(b.join(","), b.shift(), b.join(","));
			var c:Array = new Array(3);
			c[1] = {k: "mid"};
			c[5] = "far";
			trace(c.length, c[0], c[1].k, c[5]);
			var d:Array = [[1], [2, 3], [4, 5, 6], [7, 8, 9, 10], [11, 12, 13, 14, 15]];
			var flat:Array = [];
			for each (var part:Array in d)
				flat = flat.concat(part);
			trace(flat.length, flat.join(""));
			var v:Vector.<Object> = new <Object>[{k: 1}, {k: 2}];
			v.push({k: 3});
			trace(v.length, v[0].k + v[1].k + v[2].k);
			var e:Array = [1, 2];
			e.splice(1, 0, "x", "y", "z");
			e.reverse();
			trace(e.join(""), e.indexOf("x"));
		}
	}
}
