package
{
	// Array: methods, holes, for each, sort options, side effects evaluated once.
	public class T_Arrays
	{
		private static var calls:int = 0;

		private static function next():int
		{
			calls++;
			return calls - 1;
		}

		public static function run():void
		{
			var a:Array = [3, 1, 2];
			a.push(5);
			trace(a.length, a.join(","));
			trace(a.pop(), a);
			a.sort();
			trace(a);
			a.reverse();
			trace(a);
			var b:Array = a.slice(1);
			trace(b);
			a.splice(1, 1, "x", "y");
			trace(a);
			trace(a.indexOf("y"), a.indexOf("q"));
			var c:Array = new Array();
			c[3] = "d";
			trace(c.length, c[0]);
			var sum:int = 0;
			for each (var v:int in [1, 2, 3]) sum += v;
			trace(sum);
			var objs:Array = [{n: "b", v: 2}, {n: "a", v: 1}];
			objs.sortOn("n");
			trace(objs[0].n, objs[1].v);
			var nums:Array = [10, 9, 100];
			nums.sort(Array.NUMERIC);
			trace(nums);
			nums.sort();
			trace(nums);
			var con:Array = [1].concat([2, 3]);
			trace(con);
			var i:int = 0;
			var arr:Array = [0, 0, 0];
			arr[i++] += 5;
			trace(arr, i);
			arr[next()] += 1;
			trace(arr, calls);
			var grid:Array = [[1, 2], [3, 4]];
			grid[1][0] *= 10;
			trace(grid[1]);
			var words:Array = new Array("a", "b");
			trace(words.length, words.shift(), words);
			words.unshift("z");
			trace(words);
			var n:Array = new Array(3);
			trace(n.length);
			var one:Array = new Array("This door is locked."); // ONE item (Anodyne's dialogue data)
			trace(one.length, one[0]);
			var u:* = 2;
			var w:* = "x";
			trace(new Array(u).length, new Array(w).length);
		}
	}
}
