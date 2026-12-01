package
{
	// Interfaces (Kingdom 2026-11-14: Workable, Buildable). A call through an interface type must
	// reach the method of the object's own class (the tool called Workable_needsWork, which does
	// not exist); `is` / `as` with an interface must know which classes implement it.
	public class T_Interfaces
	{
		public static function run():void
		{
			var list:Array = [new Shed(), new Field(), new BigShed(), "text"];
			for each (var o:Object in list)
			{
				var j:Job = o as Job;
				trace(o is Job, j != null);
				if (j != null)
					trace(j.needsWork(), j.work(2));
			}
			var f:Job = new Field();
			trace(f.work());
		}
	}
}
