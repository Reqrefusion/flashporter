// flash.ui.Mouse: the 3DS has a touch screen and no pointer to show; hide / show only remember the
// state.
package flash.ui
{
	public final class Mouse
	{
		public static var cursor:String = "auto";
		public static const supportsCursor:Boolean = false;
		public static const supportsNativeCursor:Boolean = false;
		private static var _hidden:Boolean = false;

		public static function hide():void
		{
			_hidden = true;
		}

		public static function show():void
		{
			_hidden = false;
		}

		public static function get hidden():Boolean
		{
			return _hidden;
		}

		public static function registerCursor(name:String, cursor:Object):void {}
		public static function unregisterCursor(name:String):void {}
	}
}
