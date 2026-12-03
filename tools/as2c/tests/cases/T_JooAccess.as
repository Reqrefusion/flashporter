package
{
	import package1.*;

	// from Jangaroo's compiler tests (CoreMedia, Apache License 2.0)
	public class T_JooAccess
	{
		public static function run():void
		{
			var o:TestUnqualifiedAccess = new TestUnqualifiedAccess("a");
			new TestUnqualifiedAccess("c");
			var a1:String = o.getPrivateSlot();
			o.setPrivateSlot("b");
			o.setProtectedSlot("b");
			o.setPublicSlot("b");
			trace("0", a1, o.getPrivateSlot(), o.getProtectedSlot(), o.getPublicSlot());
			trace("1", o.testConstructorAccess(), TestUnqualifiedAccess.UNQUALIFIED_CLASS_EQUALS_QUALIFIED_CLASS);
			trace("2", TestUnqualifiedAccess.SET_BY_STATIC_INITIALIZER);
			trace("3", o.testLocalFunction(), o.testForwardPrivateUnqualified("foo"), new TestUnqualifiedAccess("z").testOtherPrivateAccess(o));
		}
	}
}
