package
{
	import package1.*;

	// from Jangaroo's compiler tests (CoreMedia, Apache License 2.0)
	public class T_JooInherit
	{
		public static function run():void
		{
			var a:TestInheritanceSuperClass = new TestInheritanceSuperClass(1);
			var b:TestInheritanceSubClass = new TestInheritanceSubClass(11, 2);
			var c:TestInheritanceSubSubClass = new TestInheritanceSubSubClass(111, 22, 3);
			trace("0", a.getSlot1(), b.getSlot1(), c.getSlot1());
			trace("1", b.getSlot2(), c.getSlot2(), c.getSlot3());
			trace("2", a.m(), b.m(), c.m());
		}
	}
}
