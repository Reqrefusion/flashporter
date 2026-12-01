// flash.filters.DisplacementMapFilter in AS3. The work is C: flash/filters.c FilterNative_displacement.
package flash.filters
{
	import flash.display.BitmapData;
	import flash.geom.Point;
	import flash.geom.Rectangle;

	public final class DisplacementMapFilter extends BitmapFilter
	{
		public var mapBitmap:BitmapData;
		public var mapPoint:Point;
		public var componentX:uint;
		public var componentY:uint;
		public var scaleX:Number;
		public var scaleY:Number;
		public var mode:String;
		public var color:uint;
		public var alpha:Number;

		public function DisplacementMapFilter(mapBitmap:BitmapData = null, mapPoint:Point = null, componentX:uint = 0,
			componentY:uint = 0, scaleX:Number = 0, scaleY:Number = 0, mode:String = "wrap", color:uint = 0, alpha:Number = 0)
		{
			this.mapBitmap = mapBitmap;
			this.mapPoint = mapPoint == null ? new Point(0, 0) : mapPoint;
			this.componentX = componentX;
			this.componentY = componentY;
			this.scaleX = scaleX;
			this.scaleY = scaleY;
			this.mode = mode;
			this.color = color;
			this.alpha = alpha;
		}

		override public function clone():BitmapFilter
		{
			return new DisplacementMapFilter(mapBitmap, mapPoint.clone(), componentX, componentY, scaleX, scaleY, mode, color, alpha);
		}

		override public function applyTo(target:BitmapData, source:BitmapData, sourceRect:Rectangle, destPoint:Point):void
		{
			if (mapBitmap != null)
				FilterNative.displacement(target, source, sourceRect, destPoint, mapBitmap, mapPoint, componentX, componentY,
					scaleX, scaleY, mode, color, alpha);
		}
	}
}
