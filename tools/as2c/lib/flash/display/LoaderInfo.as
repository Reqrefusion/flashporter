// flash.display.LoaderInfo: the SWF's own loading state. The program is all there from the start:
// bytesLoaded == bytesTotal, so preloaders go on at once.
package flash.display
{
	import flash.events.EventDispatcher;

	public class LoaderInfo extends EventDispatcher
	{
		public var url:String = "file:///game.swf";
		public var loaderURL:String = "file:///game.swf";
		public var bytesLoaded:uint = 1;
		public var bytesTotal:uint = 1;
		public var contentType:String = "application/x-shockwave-flash";
		public var frameRate:Number = 30;
		public var width:int = 0;
		public var height:int = 0;
		public var swfVersion:uint = 10;
		public var actionScriptVersion:uint = 3;
		public var parameters:Object = {};
		public var content:DisplayObject;
		public var loader:Object;
		public var sharedEvents:EventDispatcher = new EventDispatcher();
		public var applicationDomain:Object;
		public var isURLInaccessible:Boolean = false;
		public var childAllowsParent:Boolean = true;
		public var parentAllowsChild:Boolean = true;
		public var sameDomain:Boolean = true;
		public var bytes:Object;

		public function LoaderInfo()
		{
			super();
		}
	}
}
