// flash.desktop.NativeApplication (Adobe AIR). ADAPTATION: a console program has no AIR application
// object: this one has an empty applicationID, no window (activeWindow null), keyboard events
// never come from it, and exit() does nothing (the console's own menu quits).
package flash.desktop
{
	import flash.events.EventDispatcher;

	public class NativeApplication extends EventDispatcher
	{
		private static var _app:NativeApplication;

		public var applicationID:String = "";
		public var applicationDescriptor:XML = null;
		public var activeWindow:Object = null;
		public var systemIdleMode:String = "normal";
		public var autoExit:Boolean = true;
		public var idleThreshold:int = 300;
		public var runtimeVersion:String = "";
		public var publisherID:String = "";

		public static function get nativeApplication():NativeApplication
		{
			if (_app == null)
				_app = new NativeApplication();
			return _app;
		}

		public static function get supportsMenu():Boolean { return false; }
		public static function get supportsDockIcon():Boolean { return false; }
		public static function get supportsSystemTrayIcon():Boolean { return false; }

		public function exit(errorCode:int = 0):void {}
		public function activate(window:Object = null):void {}
	}
}
