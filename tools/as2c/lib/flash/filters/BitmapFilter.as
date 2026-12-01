// flash.filters.BitmapFilter written in AS3: the base of the filters of this library. A filter is
// applied by BitmapData.applyFilter (emit.py routes it to applyTo). On display objects
// (DisplayObject.filters) filters are not drawn: ADAPTATION.
package flash.filters
{
	import flash.display.BitmapData;
	import flash.geom.Point;
	import flash.geom.Rectangle;

	public class BitmapFilter
	{
		public function clone():BitmapFilter
		{
			return new BitmapFilter();
		}

		// the filtered rectangle of source into target at destPoint (the base: a plain copy)
		public function applyTo(target:BitmapData, source:BitmapData, sourceRect:Rectangle, destPoint:Point):void
		{
			target.copyPixels(source, sourceRect, destPoint);
		}

		// ---- helpers for the filters ---------------------------------------------------------------
		// a box blur of the 4 channels of `px` (w x h, ARGB), radius rx / ry, `passes` times
		public static function boxBlur(px:Vector.<uint>, w:int, h:int, rx:int, ry:int, passes:int):void
		{
			var tmp:Vector.<uint> = new Vector.<uint>(w * h);
			for (var p:int = 0; p < passes; p++) {
				if (rx > 0) blurLine(px, tmp, w, h, rx, true);
				if (ry > 0) blurLine(px, tmp, w, h, ry, false);
			}
		}

		private static function blurLine(px:Vector.<uint>, tmp:Vector.<uint>, w:int, h:int, r:int, horizontal:Boolean):void
		{
			var lines:int = horizontal ? h : w;
			var len:int = horizontal ? w : h;
			var div:Number = 2 * r + 1;
			for (var l:int = 0; l < lines; l++) {
				var sa:Number = 0, sr:Number = 0, sg:Number = 0, sb:Number = 0;
				var k:int;
				for (k = -r; k <= r; k++) {
					var c:uint = px[index(l, Math.max(0, Math.min(len - 1, k)), w, horizontal)];
					sa += c >>> 24; sr += (c >> 16) & 255; sg += (c >> 8) & 255; sb += c & 255;
				}
				for (var i:int = 0; i < len; i++) {
					tmp[index(l, i, w, horizontal)] = (uint(sa / div) << 24) | (uint(sr / div) << 16) | (uint(sg / div) << 8) | uint(sb / div);
					var out:uint = px[index(l, Math.max(0, i - r), w, horizontal)];
					var inn:uint = px[index(l, Math.min(len - 1, i + r + 1), w, horizontal)];
					sa += (inn >>> 24) - (out >>> 24);
					sr += ((inn >> 16) & 255) - ((out >> 16) & 255);
					sg += ((inn >> 8) & 255) - ((out >> 8) & 255);
					sb += (inn & 255) - (out & 255);
				}
				for (i = 0; i < len; i++)
					px[index(l, i, w, horizontal)] = tmp[index(l, i, w, horizontal)];
			}
		}

		private static function index(line:int, i:int, w:int, horizontal:Boolean):int
		{
			return horizontal ? line * w + i : i * w + line;
		}

		public static function read(source:BitmapData, r:Rectangle):Vector.<uint>
		{
			var w:int = r.width, h:int = r.height;
			var px:Vector.<uint> = new Vector.<uint>(w * h);
			for (var y:int = 0; y < h; y++)
				for (var x:int = 0; x < w; x++)
					px[y * w + x] = source.getPixel32(r.x + x, r.y + y);
			return px;
		}

		public static function write(target:BitmapData, px:Vector.<uint>, w:int, h:int, p:Point):void
		{
			for (var y:int = 0; y < h; y++)
				for (var x:int = 0; x < w; x++)
					target.setPixel32(p.x + x, p.y + y, px[y * w + x]);
		}

		// src over dst (both ARGB, not premultiplied)
		public static function over(src:uint, dst:uint):uint
		{
			var sa:Number = (src >>> 24) / 255, da:Number = (dst >>> 24) / 255;
			var oa:Number = sa + da * (1 - sa);
			if (oa <= 0)
				return 0;
			var r:uint = Math.round((((src >> 16) & 255) * sa + ((dst >> 16) & 255) * da * (1 - sa)) / oa);
			var g:uint = Math.round((((src >> 8) & 255) * sa + ((dst >> 8) & 255) * da * (1 - sa)) / oa);
			var b:uint = Math.round(((src & 255) * sa + (dst & 255) * da * (1 - sa)) / oa);
			return (uint(Math.round(oa * 255)) << 24) | (r << 16) | (g << 8) | b;
		}

		// a shadow / glow: the source's alpha, blurred, in one colour, `dx` `dy` away, under the source
		public static function shadow(target:BitmapData, source:BitmapData, r:Rectangle, p:Point, color:uint, alpha:Number,
			blurX:Number, blurY:Number, strength:Number, quality:int, dx:Number, dy:Number, inner:Boolean, knockout:Boolean, hideObject:Boolean):void
		{
			var w:int = r.width, h:int = r.height;
			var src:Vector.<uint> = read(source, r);
			var sh:Vector.<uint> = new Vector.<uint>(w * h);
			var ox:int = Math.round(dx), oy:int = Math.round(dy);
			for (var y:int = 0; y < h; y++)
				for (var x:int = 0; x < w; x++) {
					var sx:int = x - ox, sy:int = y - oy;
					var a:uint = (sx >= 0 && sy >= 0 && sx < w && sy < h) ? src[sy * w + sx] >>> 24 : 0;
					if (inner)
						a = 255 - a;
					sh[y * w + x] = a << 24;
				}
			boxBlur(sh, w, h, int(blurX / 2), int(blurY / 2), Math.max(1, quality));
			var rgb:uint = color & 0xFFFFFF;
			for (var i:int = 0; i < w * h; i++) {
				var sa:Number = Math.min(255, (sh[i] >>> 24) * strength * alpha);
				var s:uint = src[i];
				var shadowPx:uint = (uint(sa) << 24) | rgb;
				if (inner) {
					var inside:uint = (uint(Math.min(255, sa * (s >>> 24) / 255)) << 24) | rgb;
					sh[i] = knockout ? inside : over(inside, s);
				} else if (knockout || hideObject)
					sh[i] = knockout ? (uint(Math.max(0, sa - (s >>> 24))) << 24) | rgb : shadowPx;
				else
					sh[i] = over(s, shadowPx);
			}
			write(target, sh, w, h, p);
		}
	}
}
