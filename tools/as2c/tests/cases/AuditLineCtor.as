package
{
	// T_AuditLine (LSCAN-02): arguments.length in a constructor reached directly and through a Class value
	public class AuditLineCtor
	{
		public function AuditLineCtor(s:String, opt:int = 0)
		{
			trace("02", arguments.length, s, opt);
		}
	}
}
