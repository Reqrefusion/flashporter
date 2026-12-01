package
{
	// T_PrivateMethod: the same names as PrivBase's private members, other signatures
	public class PrivChild extends PrivBase
	{
		public function measure():String
		{
			return "child measure";
		}

		public function get size():String
		{
			return "child size";
		}
	}
}
