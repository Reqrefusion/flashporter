package
{
	// 2026-11-26 performance pass (audit CALLBACK_CARPISMA_FONT_SES): a static method as a value is one
	// Function (as3rt.c any_fn3 keeps it): C.m == C.m, and each evaluation of a function expression is
	// still a new one. A bound method is not kept, still equal to itself.
	public class T_SameFunction
	{
		private static function one(a:int, b:int):int
		{
			return a + b;
		}

		private static function two(a:int, b:int):int
		{
			return a * b;
		}

		private function own():int
		{
			return 7;
		}

		private static function make():Function
		{
			return function():int { return 1; };
		}

		public static function run():void
		{
			var f:Function = one;
			var g:Function = one;
			var h:Function = two;
			trace("static", f == g, f === g, f == h, f(2, 3), h(2, 3));
			var list:Array = [];
			for (var i:int = 0; i < 3; i++)
				list.push(one);
			trace("same in a loop", list[0] == list[1] && list[1] == list[2], list.indexOf(one));
			trace("expressions", make() == make());
			var t:T_SameFunction = new T_SameFunction();
			var o:Function = t.own;
			trace("bound", o(), o == t.own);
		}
	}
}
