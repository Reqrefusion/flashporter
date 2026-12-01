package
{
	public class VPBase
	{
		public var log:String = "";

		public function get v():int { return 1; }
		public function set v(x:int):void { log += "base" + x; }
	}
}
