package flash.filters
{
	import flash.display.BitmapData;
	import flash.geom.Point;
	import flash.geom.Rectangle;

	public class ConvolutionFilter extends BitmapFilter
	{
		public var matrixX:Number;
		public var matrixY:Number;
		public var matrix:Array;
		public var divisor:Number;
		public var bias:Number;
		public var preserveAlpha:Boolean;
		public var clamp:Boolean;
		public var color:uint;
		public var alpha:Number;

		public function ConvolutionFilter(matrixX:Number = 0, matrixY:Number = 0, matrix:Array = null, divisor:Number = 1, bias:Number = 0,
			preserveAlpha:Boolean = true, clamp:Boolean = true, color:uint = 0, alpha:Number = 0)
		{
			this.matrixX = matrixX;
			this.matrixY = matrixY;
			this.matrix = matrix == null ? [] : matrix;
			this.divisor = divisor;
			this.bias = bias;
			this.preserveAlpha = preserveAlpha;
			this.clamp = clamp;
			this.color = color;
			this.alpha = alpha;
		}

		override public function clone():BitmapFilter
		{
			return new ConvolutionFilter(matrixX, matrixY, matrix.slice(), divisor, bias, preserveAlpha, clamp, color, alpha);
		}

		override public function applyTo(target:BitmapData, source:BitmapData, sourceRect:Rectangle, destPoint:Point):void
		{
			var w:int = sourceRect.width, h:int = sourceRect.height;
			var src:Vector.<uint> = read(source, sourceRect);
			var out:Vector.<uint> = new Vector.<uint>(w * h);
			var mx:int = matrixX, my:int = matrixY;
			var div:Number = divisor == 0 ? 1 : divisor;
			var edge:uint = (uint(alpha * 255) << 24) | (color & 0xFFFFFF);
			for (var y:int = 0; y < h; y++)
				for (var x:int = 0; x < w; x++) {
					var sa:Number = 0, sr:Number = 0, sg:Number = 0, sb:Number = 0;
					for (var j:int = 0; j < my; j++)
						for (var i:int = 0; i < mx; i++) {
							var px:int = x + i - int(mx / 2), py:int = y + j - int(my / 2);
							var c:uint;
							if (px < 0 || py < 0 || px >= w || py >= h)
								c = clamp ? src[Math.max(0, Math.min(h - 1, py)) * w + Math.max(0, Math.min(w - 1, px))] : edge;
							else
								c = src[py * w + px];
							var k:Number = Number(matrix[j * mx + i]);
							sa += (c >>> 24) * k;
							sr += ((c >> 16) & 255) * k;
							sg += ((c >> 8) & 255) * k;
							sb += (c & 255) * k;
						}
					var a:uint = preserveAlpha ? src[y * w + x] >>> 24 : uint(Math.max(0, Math.min(255, sa / div + bias)));
					out[y * w + x] = (a << 24) | (uint(Math.max(0, Math.min(255, sr / div + bias))) << 16)
						| (uint(Math.max(0, Math.min(255, sg / div + bias))) << 8) | uint(Math.max(0, Math.min(255, sb / div + bias)));
				}
			write(target, out, w, h, destPoint);
		}
	}
}
