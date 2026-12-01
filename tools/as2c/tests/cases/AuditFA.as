package
{
	// T_AuditInit: a parent class whose field has a constant initializer and whose constructor
	// changes it
	public class AuditFA
	{
		public var x:int = 1;
		public var log:String = "";

		public function AuditFA(a:int = 3, b:int = 4)
		{
			log += "A" + arguments.length;
			x = 10;
		}
	}
}
