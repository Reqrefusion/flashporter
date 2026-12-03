package
{
	import package1.*;
	import package3.ClassToImport;

	// from Jangaroo's compiler tests (CoreMedia, Apache License 2.0)
	public class T_JooCatch
	{
		public static function run():void
		{
			var e:TestExtendError = new TestExtendError("foo", 12, {x: 3});
			trace("0", TestCatch.testCatch(function():void { throw new TestImplements(); }), TestCatch.finallyExecuted);
			trace("1", TestCatch.testCatch(function():void { throw new package3.ClassToImport(); }), TestCatch.finallyExecuted);
			trace("2", fall());
			trace("3", e.message, e.errorID, e.getData().x, e is Error);
		}

		private static function fall():String
		{
			try
			{
				TestCatch.testFallThrough();
			}
			catch (e:*)
			{
				return String(e);
			}
			return "not thrown";
		}
	}
}
