package
{
	import package1.*;

	// from Jangaroo's compiler tests (CoreMedia, Apache License 2.0)
	public class T_JooParams
	{
		public static function run():void
		{
			var o:TestParamInitializers = new TestParamInitializers();
			var r:TestRestParams = new TestRestParams();
			trace("0", o.initParams1("foo", 5), o.initParams1("foo"));
			trace("1", o.initParams2("foo", "bar", "a", 2, true), o.initParams2("foo", "bar"), o.initParams2("foo"));
			trace("2", o.initParams3("foo", "bar", "baz", "a", 2, true), o.initParams3("foo", "bar"), o.initParams3("foo"), o.initParams3()); // Jangaroo (JavaScript): undefined for null
			trace("3", o.testParamWithAnyTypeWithoutWhitespaceSyntax(), o.testParamWithAnyTypeWithoutWhitespaceSyntax2());
			trace("4", r.anyParams(1, 2, 3), r.anyParamsOptimized(1, 2, 3), r.xAndAnyParams(40, 2, 3));
		}
	}
}
