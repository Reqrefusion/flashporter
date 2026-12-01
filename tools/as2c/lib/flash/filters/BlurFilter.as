package flash.filters
{
	import flash.display.BitmapData;
	import flash.geom.Point;
	import flash.geom.Rectangle;

	public final class BlurFilter extends BitmapFilter
	{
		public var blurX:Number;
		public var blurY:Number;
		public var quality:int;

		public function BlurFilter(blurX:Number = 4, blurY:Number = 4, quality:int = 1)
		{
			this.blurX = blurX;
			this.blurY = blurY;
			this.quality = quality;
		}

		override public function clone():BitmapFilter
		{
			return new BlurFilter(blurX, blurY, quality);
		}

		override public function applyTo(target:BitmapData, source:BitmapData, sourceRect:Rectangle, destPoint:Point):void
		{
			var px:Vector.<uint> = read(source, sourceRect);
			boxBlur(px, sourceRect.width, sourceRect.height, int(blurX / 2), int(blurY / 2), Math.max(1, quality));
			write(target, px, sourceRect.width, sourceRect.height, destPoint);
		}
	}
}
