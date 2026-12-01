package
{
	public class VPChild extends VPBase
	{
		override public function get v():int { return 2 + super.v; }
		override public function set v(x:int):void { super.v = x * 10; log += "child"; }
	}
}
