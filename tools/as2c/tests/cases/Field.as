package
{
	public class Field implements Job
	{
		public function needsWork():Boolean { return false; }
		public function work(n:int = 1):int { return n + 100; }
	}
}
