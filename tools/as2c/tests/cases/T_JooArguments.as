package
{
	import package1.*;

	// from Jangaroo's compiler tests (CoreMedia, Apache License 2.0)
	public class T_JooArguments
	{
		public static function run():void
		{
			var o:* = new TestArguments();
			trace("0", o.joinArguments("a", 2, "III"), o.joinArgumentsClassic("a", 2, "III"), o.joinArgumentsAuxVar("a", 2, "III"));
			trace("1", o.joinRest("a", 2, "III"), o.joinExplicitArguments("a", 2, "III"), o.joinRestWithSeparator("/", "a", 2, "III"));
			trace("2", o.testArguments("a", 2, "III").join("/"), o.testParameterShadesArguments("foo"));
		}
	}
}
