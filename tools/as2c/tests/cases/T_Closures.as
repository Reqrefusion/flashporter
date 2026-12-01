package
{
	// Function expressions and local functions are closures (closure conversion in emit.py: the
	// captured variables live in a heap environment shared by the function and its closures).
	// Function.apply / call. Expected values: AS3 semantics (a closure sees the variable, not a copy).
	public class T_Closures
	{
		public var base:int = 100;

		public function counter(start:int):Function
		{
			var n:int = start;
			return function(step:int = 1):int { n += step; return n + base; };
		}

		public function nested():String
		{
			var a:String = "a";
			var f:Function = function():Function {
				var b:String = "b";
				return function():String { return a + b + base; };
			};
			a = "A";
			return f()();
		}

		public function hoisted():int
		{
			var r:int = twice(4); // a local function exists before its declaration
			function twice(x:int):int { return x * 2 + offset(); }
			function offset():int { return k; }
			var k:int = 1;
			return r + twice(1);
		}

		public static function run():void
		{
			var o:T_Closures = new T_Closures();
			var c:Function = o.counter(5);
			trace(c(), c(10), c());
			var c2:Function = o.counter(0);
			o.base = 0;
			trace(c2(), c());
			trace(o.nested());
			trace(o.hoisted());
			var list:Array = [3, 1, 2];
			var calls:int = 0;
			list.sort(function(x:int, y:int):int { calls++; return x - y; });
			trace(list, calls > 0);
			var fs:Array = [];
			for (var i:int = 0; i < 3; i++)
				fs.push(function():int { return i; });
			trace(fs[0](), fs[2]()); // AS3: one variable i for the whole function -> 3 3
			var add:Function = function(a:Number, b:Number):Number { return a + b; };
			trace(add.apply(null, [1, 2]), add.call(null, 3, 4));
			var bound:Function = o.nested;
			trace(bound.apply(o, []), bound.call(null));
			var rest:Function = function(first:String, ...more):String { return first + more.length + more.join("|"); };
			trace(rest("x", 1, 2), rest.apply(null, ["y"]));
			var untyped:Function = function(v) { return v + 1; };
			trace(untyped(1), untyped("1"));
		}
	}
}
