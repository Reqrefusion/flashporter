package
{
	import package2.*;

	// from Jangaroo's compiler tests (CoreMedia, Apache License 2.0)
	public class T_JooNew
	{
		public static function run():void
		{
			var o:TestNew = new TestNew();
			trace("0", o.foo(), o.testNewWithoutParens(), o.testNewCall(), o.testNewCallNoThis());
			trace("1", TestNew.testNewApplyExpr(), TestNew.testNewExpr(), TestNew.testNewStaticCall());
			trace("2", TestNew.testNewFullyQualified(), TestNew.testNewSuperClass());
		}
	}
}
