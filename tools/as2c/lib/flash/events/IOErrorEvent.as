package flash.events
{
	// Flash: IOErrorEvent extends ErrorEvent extends TextEvent; the fields of those two are here
	public class IOErrorEvent extends Event
	{
		public static const IO_ERROR:String = "ioError";
		public static const STANDARD_OUTPUT_IO_ERROR:String = "standardOutputIoError";
		public static const STANDARD_ERROR_IO_ERROR:String = "standardErrorIoError";
		public static const STANDARD_INPUT_IO_ERROR:String = "standardInputIoError";

		public var text:String;
		public var errorID:int;

		public function IOErrorEvent(type:String, bubbles:Boolean = false, cancelable:Boolean = false, text:String = "", id:int = 0)
		{
			super(type, bubbles, cancelable);
			this.text = text;
			errorID = id;
		}

		override public function clone():Event
		{
			return new IOErrorEvent(type, bubbles, cancelable, text, errorID);
		}
	}
}
