package
{
	// implements Job through its parent, and overrides one method
	public class BigShed extends Shed
	{
		override public function work(n:int = 1):int { return n * 1000; }
	}
}
