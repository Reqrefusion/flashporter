package
{
	public class StaticsB
	{
		public static var runs:int = 0;
		public static var b:int = start();

		private static function start():int
		{
			runs++;
			return 40;
		}

		public static function twice():int
		{
			return b * 2;
		}
	}
}
