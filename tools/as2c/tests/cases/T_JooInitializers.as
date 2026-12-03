package
{
	import package1.*;

	// from Jangaroo's compiler tests (CoreMedia, Apache License 2.0)
	public class T_JooInitializers
	{
		public static function run():void
		{
			trace("0", slots(TestInitializers));
			trace("1", slots(TestInitializersWithDefaultConstructor));
			trace("2", slots(TestImplicitSuper));
			trace("3", slots(TestExplicitSuper));
		}

		private static function slots(c:Class):String
		{
			var a:* = new c();
			var b:* = new c();
			return [a.getSlot1(), a.getSlot2(), a.getSlot3().nolabel, a.getSlot3().alsonolabel, a.getSlot3() === a.getSlot3(), a.getSlot3() === b.getSlot3()].join(" ");
		}
	}
}
