package
{
	// T_AuditInit: its field initializer reads the parent's field
	public class AuditFB extends AuditFA
	{
		public var y:int = x + 1;

		public function AuditFB(a:int = 5)
		{
			log += "B" + arguments.length;
			super(a);
		}
	}
}
