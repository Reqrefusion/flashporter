// flash.events.StageOrientationEvent (AIR on mobile): the console's screens never turn, so no such
// event is ever dispatched; the class is there for the code that listens for it.
package flash.events
{
	public class StageOrientationEvent extends Event
	{
		public static const ORIENTATION_CHANGE:String = "orientationChange";
		public static const ORIENTATION_CHANGING:String = "orientationChanging";

		public var beforeOrientation:String;
		public var afterOrientation:String;

		public function StageOrientationEvent(type:String, bubbles:Boolean = false, cancelable:Boolean = false, beforeOrientation:String = null, afterOrientation:String = null)
		{
			super(type, bubbles, cancelable);
			this.beforeOrientation = beforeOrientation;
			this.afterOrientation = afterOrientation;
		}

		override public function clone():Event
		{
			return new StageOrientationEvent(type, bubbles, cancelable, beforeOrientation, afterOrientation);
		}
	}
}
