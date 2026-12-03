package
{
	import package2.*;

	// from Jangaroo's compiler tests (CoreMedia, Apache License 2.0)
	public class T_JooStaticAccess
	{
		public static function run():void
		{
			trace("0", TestStaticAccess.get_s0(), TestStaticAccess.get_s0_qualified(), TestStaticAccess.get_s0_fully_qualified());
			trace("1", TestStaticAccess.get_s1(), TestStaticAccess.get_s1_qualified(), TestStaticAccess.get_s1_fully_qualified());
			trace("2", TestStaticAccess.get_s2(), TestStaticAccess.get_s2_qualified(), TestStaticAccess.get_s2_fully_qualified());
			trace("3", mod(0));
			trace("4", mod(1));
			trace("5", mod(2));
			trace("6", mod(3));
			trace("7", mod(4));
			trace("8", mod(5));
			trace("9", mod(6));
			trace("10", mod(7));
			trace("11", mod(8));
			trace("12", TestStaticAccess.get_s2_via_private_static_method());
			trace("13", TestStaticAccess.get_s2_via_private_static_method_qualified());
			trace("14", TestStaticAccess.get_s2_via_private_static_method_full_qualified());
			trace("15", TestStaticAccess2.get_s1_qualified(), TestStaticAccess2.get_s1_fully_qualified());
			trace("16", TestStaticAccess2.get_s2_qualified());
			trace("17", TestStaticAccess3.testInitOtherClass());
		}

		private static function mod(k:int):String
		{
			var A:Class = TestStaticAccess;
			switch (k)
			{
				case 0: TestStaticAccess.set_s0("a"); return [TestStaticAccess.get_s0(), TestStaticAccess.get_s0_qualified(), TestStaticAccess.get_s0_fully_qualified()].join(" ");
				case 1: TestStaticAccess.set_s0_qualified("b"); return [TestStaticAccess.get_s0(), TestStaticAccess.get_s0_qualified(), TestStaticAccess.get_s0_fully_qualified()].join(" ");
				case 2: TestStaticAccess.set_s0_fully_qualified("c"); return [TestStaticAccess.get_s0(), TestStaticAccess.get_s0_qualified(), TestStaticAccess.get_s0_fully_qualified()].join(" ");
				case 3: TestStaticAccess.set_s1("d"); return [TestStaticAccess.get_s1(), TestStaticAccess.get_s1_qualified(), TestStaticAccess.get_s1_fully_qualified()].join(" ");
				case 4: TestStaticAccess.set_s1_qualified("e"); return [TestStaticAccess.get_s1(), TestStaticAccess.get_s1_qualified(), TestStaticAccess.get_s1_fully_qualified()].join(" ");
				case 5: TestStaticAccess.set_s1_fully_qualified("f"); return [TestStaticAccess.get_s1(), TestStaticAccess.get_s1_qualified(), TestStaticAccess.get_s1_fully_qualified()].join(" ");
				case 6: TestStaticAccess.set_s2("g"); return [TestStaticAccess.get_s2(), TestStaticAccess.get_s2_qualified(), TestStaticAccess.get_s2_fully_qualified()].join(" ");
				case 7: TestStaticAccess.set_s2_qualified("h"); return [TestStaticAccess.get_s2(), TestStaticAccess.get_s2_qualified(), TestStaticAccess.get_s2_fully_qualified()].join(" ");
				case 8: TestStaticAccess.set_s2_fully_qualified("i"); return [TestStaticAccess.get_s2(), TestStaticAccess.get_s2_qualified(), TestStaticAccess.get_s2_fully_qualified()].join(" ");
			}
			return null;
		}
	}
}
