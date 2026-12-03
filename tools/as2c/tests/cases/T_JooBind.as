package
{
	import package1.*;

	// from Jangaroo's compiler tests (CoreMedia, Apache License 2.0)
	public class T_JooBind
	{
		public static function run():void
		{
			var o:TestBind = new TestBind("foo");
			trace("0", o.boundField());
			trace("1", o.getState(), o.testInvokeLocalVar(), o.testInvokeLocalVarUnqualified(), o.testInvokeParameter());
			trace("2", o.testInvokeParameterUnqualified(), o.testInvokeParameterUnqualifiedPrivate(), o.testInvokeObjectField(), o.testLocalFunction());
			trace("3", o.testLocalFunctionIde(), o.testLocalFunctionUnqualified());
			trace("4", o.testNotBound.call({getState: function():String { return "bar"; }})); // Jangaroo (JavaScript): bar (a method closure keeps its object in Flash)
			trace("5", TestBind.testStaticNotBound().call("bar") == "bar");
			trace("6", o.testInvokeLocalVarMethod(), o.testInvokeFieldMethod(), o.testInvokeFieldMethodThroughLocalFunction(), o.testInvokeFieldMethodThroughLocalFunctionExpr());
			trace("7", o.testDontInvokeFieldMethodThroughLocalFunction());
			trace("8", o.testDontInvokeFieldMethodThroughLocalFunctionExpr());
			trace("9", o.testReturn());
			trace("10", o.testBindMethodInBinaryOpExpr(), o.testBindTwiceReturnsSameFunction(), o.testDelete());
		}
	}
}
