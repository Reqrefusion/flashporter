package
{
	import package2.*;

	// from Jangaroo's compiler tests (CoreMedia, Apache License 2.0)
	public class T_JooStatements
	{
		public static function run():void
		{
			var o:TestStatements = new TestStatements;
			var d1:Object = {tobedeleted: 42};
			o.testDelete1(d1);
			var d2:Object = {tobedeleted: 42};
			o.testDelete2(d2, "tobedeleted");
			o.testReturnVoid();
			trace("0", o.testIf(true, 200, 300), o.testIf(false, 200, 300), o.testIfThenElse(true, 200, 300), o.testIfThenElse(false, 200, 300));
			trace("1", o.testWhile(5), o.testFor(5), o.testFor2(5), o.testDoWhile(5));
			trace("2", o.testForIn({y: 2, x: 1, z: 3}));
			trace("3", o.testForIn2({y: 2, x: 1, z: 3}));
			trace("4", o.testForEach({y: 2, x: 1, z: 3}));
			trace("5", o.testForEach2({y: 2, x: 1, z: 3}));
			trace("6", o.testForEach3({y: 2, x: 1, z: 3}));
			trace("7", o.testForEach4());
			trace("8", o.testForWithLValue({y: 2, x: 1, z: 3}));
			trace("9", o.testForEachWithLValue({y: 2, x: 1, z: 3}));
			trace("10", o.testSwitch(1, 1, 11, 2, 22, 33), o.testSwitch(2, 1, 11, 2, 22, 33), o.testSwitch(3, 1, 11, 2, 22, 33));
			trace("11", typeof d1.tobedeleted, typeof d2.tobedeleted);
			trace("12", o.testTryCatchFinally(new Error("foo")));
			trace("13", o.testTryCatchFinally(new String("bar")));
			trace("14", o.cleanedUp);
			trace("15", o.breaks());
		}
	}
}
