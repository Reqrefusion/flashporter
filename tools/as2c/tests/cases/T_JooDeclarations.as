package
{
	import package1.*;

	// from Jangaroo's compiler tests (CoreMedia, Apache License 2.0)
	public class T_JooDeclarations
	{
		public static function run():void
		{
			var o:TestMultiDeclarations = new TestMultiDeclarations();
			trace("0", o.testFields());
			trace("1", o.testVariables());
			trace("2", o.testForLoops(["This", "is", "a", "test"]));
		}
	}
}
