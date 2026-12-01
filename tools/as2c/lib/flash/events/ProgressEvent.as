package flash.events
{
	public class ProgressEvent extends Event
	{
		public static const PROGRESS:String = "progress";
		public static const SOCKET_DATA:String = "socketData";
		public static const STANDARD_ERROR_DATA:String = "standardErrorData";
		public static const STANDARD_INPUT_PROGRESS:String = "standardInputProgress";
		public static const STANDARD_OUTPUT_DATA:String = "standardOutputData";

		public var bytesLoaded:Number;
		public var bytesTotal:Number;

		public function ProgressEvent(type:String, bubbles:Boolean = false, cancelable:Boolean = false, bytesLoaded:Number = 0, bytesTotal:Number = 0)
		{
			super(type, bubbles, cancelable);
			this.bytesLoaded = bytesLoaded;
			this.bytesTotal = bytesTotal;
		}

		override public function clone():Event
		{
			return new ProgressEvent(type, bubbles, cancelable, bytesLoaded, bytesTotal);
		}
	}
}
