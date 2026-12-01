package
{
	public class StaticsA
	{
		public static var a:int = StaticsB.b + 1;
		public static var list:Array = [StaticsB.b, StaticsB.twice()];
	}
}
