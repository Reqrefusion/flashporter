// flash.system.System: memory numbers are not measured here (0); gc / pause are no-ops (the
// as2c collector runs on its own).
package flash.system
{
	public final class System
	{
		public static var useCodePage:Boolean = false;

		public static function get totalMemory():uint { return 0; }
		public static function get totalMemoryNumber():Number { return 0; }
		public static function get freeMemory():Number { return 0; }
		public static function get privateMemory():Number { return 0; }
		public static function gc():void {}
		public static function pauseForGCIfCollectionImminent(imminence:Number = 0.75):void {}
		public static function pause():void {}
		public static function resume():void {}
		public static function exit(code:uint):void {}
		public static function setClipboard(string:String):void {}
	}
}
