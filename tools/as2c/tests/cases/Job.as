package
{
	// an interface (Kingdom's Workable / Buildable)
	public interface Job
	{
		function needsWork():Boolean;
		function work(n:int = 1):int;
	}
}
