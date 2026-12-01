package flash.system
{
	public final class SecurityDomain
	{
		private static var _current:SecurityDomain;
		public var domainID:String = "console";

		public static function get currentDomain():SecurityDomain
		{
			if (_current == null)
				_current = new SecurityDomain();
			return _current;
		}
	}
}
