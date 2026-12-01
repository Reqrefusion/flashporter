package
{
	// T_LangGaps: an Array subclass whose static method names `length` (Canabalt's FlxArray.getRandom):
	// a static method's scope is the class object, whose length is the constructor's parameter count
	public dynamic class LG_Box extends Array
	{
		public static function count():int
		{
			return length;
		}
	}
}
