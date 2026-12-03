package
{
	import package1.*;

	// from Jangaroo's compiler tests (CoreMedia, Apache License 2.0)
	public class T_JooSetter
	{
		public static function run():void
		{
			var o:TestGetterSetter = new TestGetterSetter();
			o.foo = "1234";
			var s:TestSetterOverride = new TestSetterOverride();
			s.foo = "5678";
			trace("0", o.foo, s.foo);
			trace("1", set(o)); // Jangaroo (JavaScript): NaN
		}

		private static function set(o:TestGetterSetter):String
		{
			o.foo = "foo";
			return o.foo;
		}
	}
}
