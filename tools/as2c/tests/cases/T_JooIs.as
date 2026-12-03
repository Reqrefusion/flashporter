package
{
	import package1.*;

	// from Jangaroo's compiler tests (CoreMedia, Apache License 2.0)
	public class T_JooIs
	{
		public static function run():void
		{
			var i:TestInheritImplements = new TestInheritImplements();
			trace("0", TestIs.testIs(new TestIs(), TestIs));
			trace("1", TestIs.testIs(new TestImplementsSubInterface(), TestSubInterface));
			trace("2", TestIs.testIs(new TestImplementsSubInterface(), TestInterface));
			trace("3", TestIs.testIs(new TestIs(), String));
			trace("4", TestIs.testIs("foo", String));
			trace("5", TestIs.testIs(new String("foo"), String));
			trace("6", TestIs.testIs(new TypeError("foo"), Error));
			trace("7", TestIs.testIs(new TypeError("foo"), TypeError));
			trace("8", TestIs.testIs(TestIs, Class));
			trace("9", TestIs.testIs(i, TestInheritImplements));
			trace("10", TestIs.testIs(i, TestInterface2));
			trace("11", TestIs.testIs(i, TestImplements));
			trace("12", TestIs.testIs(i, TestInterface));
			trace("13", TestIs.testIs(i, Object));
			trace("14", TestIs.testIs(i, Number));
			trace("15", TestIs.testIs(7, Number));
			trace("16", TestIs.testIs(7, int));
			trace("17", TestIs.testConcreteIs());
			trace("18", i.implementMe("house"), i.implementMe2("house"));
			trace("19", TestIs.testIsInt(0), TestIs.testIsUint(0));
			trace("20", TestIs.testIsInt(123), TestIs.testIsUint(123));
			trace("21", TestIs.testIsInt(new Number(123)), TestIs.testIsUint(new Number(123)));
			trace("22", TestIs.testIsInt(-123), TestIs.testIsUint(-123));
			trace("23", TestIs.testIsInt(new Number(-123)), TestIs.testIsUint(new Number(-123)));
			trace("24", TestIs.testIsInt(123.4), TestIs.testIsUint(123.4));
			trace("25", TestIs.testIsInt(-123.4), TestIs.testIsUint(-123.4));
			trace("26", TestIs.testIsInt(NaN), TestIs.testIsUint(NaN));
			trace("27", TestIs.testIsInt("foo"), TestIs.testIsUint("foo"));
		}
	}
}
