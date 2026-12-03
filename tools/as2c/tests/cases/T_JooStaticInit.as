package
{
	import package2.*;

	// from Jangaroo's compiler tests (CoreMedia, Apache License 2.0)
	public class T_JooStaticInit
	{
		public static function run():void
		{
			var o:Object = {slot: "bad"};
			TestStaticInitializer.FUN.call(o, "something");
			var p:Object = {slot: "bad"};
			TestStaticInitializer.FUN2_PUBLIC.call(p, "something");
			trace("0", TestStaticInitializer.s1);
			trace("1", TestStaticInitializer.s2);
			trace("2", TestStaticInitializer.s3);
			trace("3", TestStaticInitializer.fv);
			trace("4", TestStaticInitializer.return1(), TestStaticInitializer.return2());
			trace("5", typeof TestStaticInitializer.FUN);
			trace("6", o.slot);
			trace("7", p.slot);
		}
	}
}
