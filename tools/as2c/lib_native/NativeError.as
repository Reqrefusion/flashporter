// Declaration of the engine's handler of uncaught errors (as3/as3rt.c NativeError_uncaught): Flash Player
// (the release player a game runs in) shows nothing and goes on; the engine writes one line to stderr.
package
{
	public class NativeError
	{
		public static function uncaught(error:*):void {}
	}
}
