// flash.desktop.NativeProcess (Adobe AIR): starting another program. AIR answers isSupported = false
// on a device without it (mobile, TV), and start() then throws IllegalOperationError #3219; the
// console is such a device.
package flash.desktop
{
	import flash.errors.IllegalOperationError;
	import flash.events.EventDispatcher;
	import flash.utils.ByteArray;

	public class NativeProcess extends EventDispatcher
	{
		public var standardOutput:ByteArray = new ByteArray();
		public var standardError:ByteArray = new ByteArray();
		public var standardInput:ByteArray = new ByteArray();
		public var running:Boolean = false;

		public function NativeProcess()
		{
			super();
		}

		public static function get isSupported():Boolean { return false; }

		public function start(info:NativeProcessStartupInfo):void
		{
			throw new IllegalOperationError("Error #3219: The NativeProcess could not be started. 'Not supported in current profile.'", 3219);
		}

		public function exit(force:Boolean = false):void {}
		public function closeInput():void {}
	}
}
