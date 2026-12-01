package
{
	public class Shed implements Job
	{
		public function needsWork():Boolean { return true; }
		public function work(n:int = 1):int { return n * 10; }
	}
}
