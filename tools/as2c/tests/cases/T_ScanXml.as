package
{
	// Code scan 2026-11-27 KS-41: xml.attribute(null) passed NULL to strcmp (a crash). AS3 looks up the
	// attribute named "null" (the name is String(null)).
	public class T_ScanXml
	{
		public static function run():void
		{
			var x:XML = <a null="1" b="2"/>;
			var n:String = null;
			trace(x.attribute(n), x.attribute("b"));
			var y:XML = <c/>;
			trace("[" + y.attribute(n) + "]");
		}
	}
}
