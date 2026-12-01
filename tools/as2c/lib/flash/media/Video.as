// flash.media.Video: a display object that shows a NetStream or a Camera. The console plays no
// video streams (no NetStream decoder, no camera attached): a Video draws nothing, as one with
// nothing attached does in Flash.
package flash.media
{
	import flash.display.DisplayObject;

	public class Video extends DisplayObject
	{
		public var deblocking:int = 0;
		public var smoothing:Boolean = false;
		public var videoWidth:int = 0;
		public var videoHeight:int = 0;
		private var w:Number;
		private var h:Number;

		public function Video(width:int = 320, height:int = 240)
		{
			super();
			w = width;
			h = height;
		}

		public function attachNetStream(netStream:Object):void {}
		public function attachCamera(camera:Object):void {}
		public function clear():void {}
	}
}
