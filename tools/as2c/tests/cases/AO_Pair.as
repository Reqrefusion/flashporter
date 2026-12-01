package
{
	// T_ArgOrder: constructor arguments are evaluated from left to right
	public class AO_Pair
	{
		public var text:String;

		public function AO_Pair(a:int, b:int)
		{
			text = a + "/" + b;
		}
	}
}
