package flash.events
{
	public class NativeProcessExitEvent extends Event
	{
		public static const EXIT:String = "exit";

		public var exitCode:Number;

		public function NativeProcessExitEvent(type:String, bubbles:Boolean = false, cancelable:Boolean = false, exitCode:Number = NaN)
		{
			super(type, bubbles, cancelable);
			this.exitCode = exitCode;
		}

		override public function clone():Event
		{
			return new NativeProcessExitEvent(type, bubbles, cancelable, exitCode);
		}
	}
}
