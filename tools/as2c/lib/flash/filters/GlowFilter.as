package flash.filters
{
	import flash.display.BitmapData;
	import flash.geom.Point;
	import flash.geom.Rectangle;

	public final class GlowFilter extends BitmapFilter
	{
		public var color:uint;
		public var alpha:Number;
		public var blurX:Number;
		public var blurY:Number;
		public var strength:Number;
		public var quality:int;
		public var inner:Boolean;
		public var knockout:Boolean;

		public function GlowFilter(color:uint = 0xFF0000, alpha:Number = 1, blurX:Number = 6, blurY:Number = 6, strength:Number = 2,
			quality:int = 1, inner:Boolean = false, knockout:Boolean = false)
		{
			this.color = color;
			this.alpha = alpha;
			this.blurX = blurX;
			this.blurY = blurY;
			this.strength = strength;
			this.quality = quality;
			this.inner = inner;
			this.knockout = knockout;
		}

		override public function clone():BitmapFilter
		{
			return new GlowFilter(color, alpha, blurX, blurY, strength, quality, inner, knockout);
		}

		override public function applyTo(target:BitmapData, source:BitmapData, sourceRect:Rectangle, destPoint:Point):void
		{
			shadow(target, source, sourceRect, destPoint, color, alpha, blurX, blurY, strength, quality, 0, 0, inner, knockout, false);
		}
	}
}
