package
{
	import package1.*;

	// from Jangaroo's compiler tests (CoreMedia, Apache License 2.0)
	public class T_JooCast
	{
		public static function run():void
		{
			var o:TestTypeCast = new TestTypeCast();
			trace("0", TestTypeCast.testAsCast(o) === o);
			trace("1", cast(o)); // Jangaroo (JavaScript): the object, no error
			trace("2", TestTypeCast.testCastToUint(123.9), TestTypeCast.testCastToUint(-.1), TestTypeCast.testCastToUint(-.9), TestTypeCast.testCastToUint(-1), TestTypeCast.testCastToUint(-2.9));
		}

		private static function cast(o:Object):String
		{
			try
			{
				TestTypeCast.testFunctionCast(o);
			}
			catch (e:TypeError)
			{
				return "TypeError " + e.errorID;
			}
			return "no error";
		}
	}
}
