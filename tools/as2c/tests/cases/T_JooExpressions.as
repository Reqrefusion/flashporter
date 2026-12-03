package
{
	import package2.*;

	// from Jangaroo's compiler tests (CoreMedia, Apache License 2.0)
	public class T_JooExpressions
	{
		public static function run():void
		{
			var o:TestExpressions = new TestExpressions;
			trace("0", o.testCond(true, 200, 300), o.testCond(false, 200, 300), o.testCommaExprAsArrayIndex("foo"));
			trace("1", o.testParenExpr(11), o.testBinOpExpr(12), (o.testFunExpr(13))(10), o.testPrefixOpExpr(14), o.testPostfixOpExpr(15));
			trace("2", codes(o.testStringLiteralsDQ()));
			trace("3", codes(o.testStringLiteralsSQ()));
			trace("4", o.testStringLiterals3());
			trace("5", o.testStringLiterals4());
			trace("6", codes(o.testCharLiterals()));
			trace("7", o.testRegexpLiterals());
			trace("8", o.antitestRegexpLiterals1(), o.antitestRegexpLiterals2(99 * 2, 2, {p: 3}), o.antitestRegexpLiterals3());
			trace("9", o.testObjectLiterals(), o.testNestedObjectLiterals(), o.testObjectLiteralWithFun());
			trace("10", o.testObjectLiteralsInBooleanShortcuts(false, true, 99), o.testObjectLiteralsInBooleanShortcuts({x: 9, y: 10}, true, 99), o.testObjectLiteralsInBooleanShortcuts({x: 9, y: 10}, false, 88));
			trace("11", "[" + o.testArrayLiterals1() + "]", o.testArrayLiterals2(), o.testArrayLiterals3(), o.testArrayLiterals4());
			trace("12", o.testIsPrecedence(), o.testIn({a: 1}, "a"), o.testIn({a: 1}, "b"), o.testAssignOpExpr(7));
		}

		private static function codes(s:String):String
		{
			var r:Array = [];
			for (var i:int = 0; i < s.length; i++)
				r.push(s.charCodeAt(i));
			return r.join(" ");
		}
	}
}
