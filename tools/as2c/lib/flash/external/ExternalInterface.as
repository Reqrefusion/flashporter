// flash.external.ExternalInterface: there is no web page around the console's program
// (available = false; Flash's call answers null then).
package flash.external
{
	public final class ExternalInterface
	{
		public static const available:Boolean = false;
		public static var marshallExceptions:Boolean = false;
		public static const objectID:String = null;

		public static function call(functionName:String, ...args):*
		{
			return null;
		}

		public static function addCallback(functionName:String, closure:Function):void
		{
		}
	}
}
