// flash.display.ShaderJob: runs a Shader over data. ADAPTATION: no Pixel Bender (see Shader): start()
// does nothing but report the job as done (ShaderEvent.COMPLETE is not sent).
package flash.display
{
	import flash.events.EventDispatcher;

	public class ShaderJob extends EventDispatcher
	{
		public var shader:Shader;
		public var target:Object;
		public var width:int;
		public var height:int;
		public var progress:Number = 0;

		public function ShaderJob(shader:Shader = null, target:Object = null, width:int = 0, height:int = 0)
		{
			this.shader = shader;
			this.target = target;
			this.width = width;
			this.height = height;
		}

		public function start(waitForCompletion:Boolean = false):void
		{
			progress = 1;
		}

		public function cancel():void
		{
		}
	}
}
