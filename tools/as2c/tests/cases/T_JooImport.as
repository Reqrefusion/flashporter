package
{
	import package2.*;

	// from Jangaroo's compiler tests (CoreMedia, Apache License 2.0)
	public class T_JooImport
	{
		public static function run():void
		{
			trace("0", TestImport.main(null));
			trace("1", TestInclude.testIncludeSameDir(), TestInclude.testIncludeOtherDir());
			trace("2", new TestImport().testVectorResultInApi());
		}
	}
}
