package
{
	import package2.*;

	// from Jangaroo's compiler tests (CoreMedia, Apache License 2.0)
	public class T_JooSemicolon
	{
		public static function run():void
		{
			var o:TestSemicolonInsertion = new TestSemicolonInsertion;
			o.testMissingBeforeBlockEnd();
			o.testMissingAfterRegexp();
			o.testMissingBeforeBlockEnd2();
			o.testMissingButNewLine();
			o.testMissingAfterReturn();
			trace("0", o.testMissingAfterContinue());
			trace("1", o.testMissingAfterBreak());
			trace("2", o.testMissingBeforePostfixPlusPlus(), o.testMissingBeforePostfixMinusMinus());
			trace("3", o.testReturnPreIncrement(100), o.testReturnPostIncrement(100), o.testReturnPreDecrement(100), o.testReturnPostDecrement(100));
			trace("4", TestSemicolonInsertion.SOME_CONSTANT);
			trace("5", new TestSuperflousSemicolons() != null);
		}
	}
}
