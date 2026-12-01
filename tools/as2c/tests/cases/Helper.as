package
{
	// helper class of T_Classes and T_Control
	public class Helper
	{
		// the default value is a constant of ANOTHER class
		public static function twice(n:int = Animal.LEGS):int
		{
			return n * 2;
		}

		public static function apply(f:Function, v:int):int
		{
			return f(v);
		}

		// the member name arrives as a String: like Anodyne's EventScripts.send_property_to
		public static function setProp(o:*, prop:String, v:*):void
		{
			o[prop] = v;
		}

		public static function inc(v:int):int
		{
			return v + 1;
		}
	}
}
