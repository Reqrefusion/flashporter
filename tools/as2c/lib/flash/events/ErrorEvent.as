package flash.events
{
	public class ErrorEvent extends TextEvent
	{
		public static const ERROR:String = "error";

		private var _errorID:int;

		public function ErrorEvent(type:String, bubbles:Boolean = false, cancelable:Boolean = false, text:String = "", id:int = 0)
		{
			super(type, bubbles, cancelable, text);
			_errorID = id;
		}

		public function get errorID():int
		{
			return _errorID;
		}

		override public function clone():Event
		{
			return new ErrorEvent(type, bubbles, cancelable, text, _errorID);
		}
	}
}
