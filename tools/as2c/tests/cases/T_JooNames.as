package
{
	import package1.*;

	// from Jangaroo's compiler tests (CoreMedia, Apache License 2.0)
	public class T_JooNames
	{
		public static function run():void
		{
			var o:TestMemberNames = new TestMemberNames();
			var l:TestLocalVariables = new TestLocalVariables();
			TestSelfAwareness.main();
			trace("0", o.foo(), TestMemberNames.foo());
			trace("1", o.bar(), TestMemberNames.bar());
			trace("2", l.m(10), l.m2(10));
			trace("3", TestHelperClasses.getConstantFromHelperClass(), TestHelperClasses.getText());
			trace("4", new TestRecursiveFunction().testFib(7));
			trace("5", testVariable.getSlot1(), TestTestVariable.getTestVariable().getSlot1());
			trace("6", testFunction().getSlot1(), TestTestFunction.invokeTestFunction().getSlot1());
		}
	}
}
