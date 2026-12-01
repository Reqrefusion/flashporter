// flash.net.FileReference: the console has no file dialog; browse / save / download end as if the
// user pressed Cancel (Event.CANCEL), Flash's answer when no file is chosen.
package flash.net
{
	import flash.events.Event;
	import flash.events.EventDispatcher;
	import flash.utils.TimerQueue;

	public class FileReference extends EventDispatcher
	{
		public var name:String;
		public var size:Number = 0;
		public var type:String;
		public var creationDate:Date;
		public var modificationDate:Date;
		public var creator:String;
		public var data:Object;
		public var extension:String;

		public function FileReference()
		{
			super();
		}

		private function cancelSoon():void
		{
			var self:FileReference = this;
			TimerQueue.add(function():void { self.dispatchEvent(new Event(Event.CANCEL)); }, 0, [], false);
		}

		public function browse(typeFilter:Array = null):Boolean { cancelSoon(); return true; }
		public function save(data:*, defaultFileName:String = null):void { cancelSoon(); }
		public function download(request:URLRequest, defaultFileName:String = null):void { cancelSoon(); }
		public function upload(request:URLRequest, uploadDataFieldName:String = "Filedata", testUpload:Boolean = false):void { cancelSoon(); }
		public function load():void { cancelSoon(); }
		public function cancel():void {}
	}
}
