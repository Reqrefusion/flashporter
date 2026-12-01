// flash.accessibility.Accessibility: no screen reader on the console (active is false, as Flash
// Player reports without one).
package flash.accessibility
{
	public final class Accessibility
	{
		public static function get active():Boolean { return false; }
		public static function updateProperties():void {}
		public static function sendEvent(source:Object, childID:uint, eventType:uint, nonHTML:Boolean = false):void {}
	}
}
