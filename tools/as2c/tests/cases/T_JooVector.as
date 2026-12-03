package
{
	import package1.*;

	// from Jangaroo's compiler tests (CoreMedia, Apache License 2.0)
	public class T_JooVector
	{
		public static function run():void
		{
			trace("0", TestVector.testConstructorAndSingleAssignment("foo", "bar"), TestVector.testIntConstructorAndSingleAssignment(9, 7));
			trace("1", TestVector.testConversion("foo", "bar"), TestVector.testLiteral("foo", "bar"), TestVector.testForEach("foo", "bar"));
		}
	}
}
