package
{
	// helper class of T_NullAsLocal
	public class NL_Voice
	{
		public var pos:int;
		public var on:Boolean;
		public var next:NL_Voice;

		public function NL_Voice(p:int = 0)
		{
			pos = p;
		}
	}
}
