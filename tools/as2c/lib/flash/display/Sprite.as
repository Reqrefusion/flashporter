package flash.display
{
	public class Sprite extends DisplayObjectContainer
	{
		public var buttonMode:Boolean = false;
		public var useHandCursor:Boolean = true;
		public var hitArea:Sprite;
		public var soundTransform:Object;
		private var _graphics:Graphics;

		public function get graphics():Graphics
		{
			if (_graphics == null)
				_graphics = new Graphics();
			return _graphics;
		}

		override public function contentRect():Array
		{
			return _graphics == null ? null : _graphics.bounds();
		}

		override public function renderContent(target:BitmapData, m:Array, ct:Array):void
		{
			if (_graphics != null)
				_graphics.render(target, m, ct);
		}

		override public function pixelContent():Boolean
		{
			return _graphics != null && _graphics.hasPaths();
		}

		override public function contentRecordable(target:BitmapData, m:Array, ct:Array):Boolean
		{
			return _graphics != null && _graphics.recordableOn(target, m, ct);
		}

		override public function contentCacheKey():int
		{
			return _graphics != null ? _graphics.contentKey() : -1;
		}

		public function startDrag(lockCenter:Boolean = false, bounds:Object = null):void {}
		public function stopDrag():void {}

		public function Sprite()
		{
			super();
		}
	}
}
