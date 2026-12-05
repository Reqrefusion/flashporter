// flash.text.TextField written in AS3 (tools/as2c/lib). Layout here, glyphs from the engine
// (TextRender: flash/text.c, the game's fonts rasterised by tools/port.py). Rules from the Flash
// documentation:
// * a 2-pixel gutter on every side; width / height 100 by default;
// * lines break at "\n" / "\r" (and <br> / </p> in htmlText); with wordWrap also between words
//   that do not fit in width - 4;
// * autoSize LEFT / CENTER / RIGHT: the field takes textWidth + 4 x textHeight + 4, anchored on
//   that side; NONE keeps its size;
// * textWidth: the widest line; textHeight: the lines' heights;
// * setTextFormat without a range, or over the whole text, sets the format of the whole text;
//   defaultTextFormat is used for text set later.
// ADAPTATION: one format for the whole text (a range smaller than the text changes the whole text
// too); bold / italic / underline are not drawn differently; only ASCII glyphs are drawn.
package flash.text
{
	import flash.display.BitmapData;
	import flash.display.InteractiveObject;
	import flash.geom.Rectangle;

	public class TextField extends InteractiveObject
	{
		public var antiAliasType:String = "normal";
		public var gridFitType:String = "pixel";
		public var sharpness:Number = 0;
		public var thickness:Number = 0;
		public var embedFonts:Boolean = false;
		public var selectable:Boolean = true;
		public var type:String = "dynamic";
		public var background:Boolean = false;
		public var backgroundColor:uint = 0xFFFFFF;
		public var border:Boolean = false;
		public var borderColor:uint = 0x000000;
		public var maxChars:int = 0;
		public var restrict:String;
		public var displayAsPassword:Boolean = false;
		public var condenseWhite:Boolean = false;
		public var mouseWheelEnabled:Boolean = true;
		public var alwaysShowSelection:Boolean = false;
		public var useRichTextClipboard:Boolean = false;
		public var styleSheet:Object;
		public var scrollH:int = 0;

		private var _text:String = "";
		private var _format:TextFormat;
		private var _default:TextFormat;
		// _format is a copy of _default not changed since: setting the text needs no new copy (a game
		// sets a text every frame: 15 578 copies of the same format in a Snailiad replay; audit, 2026-11-26)
		private var _formatIsDefault:Boolean = true;
		private var _autoSize:String = "none";
		private var _wordWrap:Boolean = false;
		private var _multiline:Boolean = false;
		private var _width:Number = 100;
		private var _height:Number = 100;
		private var _scrollV:int = 1;
		private var _lines:Array;   // [start, length, width] per line, null when the text changed

		public function TextField()
		{
			super();
			_default = new TextFormat("Times New Roman", 12, 0, false, false, false, "", "", "left", 0, 0, 0, 0);
			_format = _default.copy();
		}

		// ---- the format ------------------------------------------------------------------------
		public function get defaultTextFormat():TextFormat
		{
			return _default.copy();
		}

		public function set defaultTextFormat(f:TextFormat):void
		{
			_default = _default.copy();
			_default.mergeFrom(f);
			if (_text.length == 0) {
				_format = _default.copy();
				_formatIsDefault = true;
			} else
				_formatIsDefault = false; /* _format is a copy of the default before */
		}

		public function setTextFormat(format:TextFormat, beginIndex:int = -1, endIndex:int = -1):void
		{
			var font:String = fontName(), size:int = fontSize();
			var spacing:Object = _format.letterSpacing;
			_format.mergeFrom(format);
			_formatIsDefault = false;
			// the lines depend on the font, its size and the letter spacing only (layout, widthOf): an alignment or a
			// colour keeps them. Flixel 2.5's FlxText.calcFrame sets the format 2-4 times a draw (a centred line drawn
			// left aligned, its shadow colour, back): each laid the text out again (Kingdom, 2026-11-27)
			if (fontName() != font || fontSize() != size || _format.letterSpacing != spacing)
				_lines = null;
			autoSizeNow();
		}

		public function getTextFormat(beginIndex:int = -1, endIndex:int = -1):TextFormat
		{
			return _format.copy();
		}

		private function fontName():String
		{
			return _format.font;
		}

		private function fontSize():int
		{
			return _format.size == null ? 12 : int(_format.size);
		}

		// ---- text --------------------------------------------------------------------------------
		public function get text():String
		{
			return _text;
		}

		public function set text(value:String):void
		{
			if (value == null)
				throw new TypeError("Error #2007: Parameter text must be non-null.", 2007);
			// ADAPTATION: a text of the game's port/texts.json "screen" is shown as the port wrote it (a key
			// of the keyboard named as the console's button; as3rt.c NativeText_screen): the whole text, word for word
			var cr:String = toCR(NativeText.screen(value));
			// the same text in the default format: nothing changes, the lines stay laid out. Flixel's FlxText and
			// the games set their text every frame; each set laid it out again, character by character (Kingdom:
			// ~10% of the 3DS's time in TextField.widthOf / TextRender.advance, azahar_profile.py 2026-11-27)
			if (cr == _text && _formatIsDefault && _lines != null)
				return;
			_text = cr;
			if (!_formatIsDefault) {
				_format = _default.copy();
				_formatIsDefault = true;
			}
			_lines = null;
			autoSizeNow();
		}

		public function appendText(newText:String):void
		{
			_text += toCR(newText);
			_lines = null;
			autoSizeNow();
		}

		// line ends as "\r" (Flash keeps them so). A text with no "\n" has nothing to change: it is not
		// split and joined twice (most texts a game sets each frame; audit SINIR_METIN_SES, 2026-11-26)
		private static function toCR(s:String):String
		{
			if (s.indexOf("\n") < 0)
				return s;
			return s.split("\r\n").join("\r").split("\n").join("\r");
		}

		/* Flash Player's (undocumented) paste of rich text: the text without its markup */
		public function insertXMLText(beginIndex:int, endIndex:int, richText:String, pasting:Boolean = false):void
		{
			replaceText(beginIndex, endIndex, richText.replace(/<[^>]*>/g, ""));
		}

		public function replaceText(beginIndex:int, endIndex:int, newText:String):void
		{
			_text = _text.substring(0, beginIndex) + newText + _text.substring(endIndex);
			_lines = null;
			autoSizeNow();
		}

		public function get htmlText():String
		{
			return _text;
		}

		// the text of the HTML without its tags; <br> and </p> end a line; the usual entities
		public function set htmlText(value:String):void
		{
			value = NativeText.screen(value); // port/texts.json "screen", as in set text
			var out:String = "";
			var i:int = 0;
			while (i < value.length) {
				var ch:String = value.charAt(i);
				if (ch == "<") {
					var end:int = value.indexOf(">", i);
					if (end < 0)
						break;
					var tag:String = value.substring(i + 1, end).toLowerCase();
					if (tag == "br" || tag == "br/" || tag == "br /" || tag == "/p")
						out += "\r";
					i = end + 1;
				} else if (ch == "&") {
					var semi:int = value.indexOf(";", i);
					var ent:String = semi > i ? value.substring(i + 1, semi) : "";
					var rep:String = ent == "lt" ? "<" : ent == "gt" ? ">" : ent == "amp" ? "&" : ent == "quot" ? "\"" : ent == "apos" ? "'" : ent == "nbsp" ? " " : null;
					if (rep != null) {
						out += rep;
						i = semi + 1;
					} else {
						out += ch;
						i++;
					}
				} else {
					out += ch;
					i++;
				}
			}
			if (out.length > 0 && out.charAt(out.length - 1) == "\r")
				out = out.substring(0, out.length - 1);
			text = out;
		}

		public function get length():int
		{
			return _text.length;
		}

		public function get textColor():uint
		{
			return _format.color == null ? 0 : uint(_format.color);
		}

		public function set textColor(value:uint):void
		{
			_format.color = value;
			_formatIsDefault = false;
		}

		// ---- size --------------------------------------------------------------------------------
		public function get autoSize():String
		{
			return _autoSize;
		}

		public function set autoSize(value:String):void
		{
			if (value != "none" && value != "left" && value != "center" && value != "right")
				throw new ArgumentError("Error #2008: Parameter autoSize must be one of the accepted values.", 2008);
			_autoSize = value;
			autoSizeNow();
		}

		public function get wordWrap():Boolean
		{
			return _wordWrap;
		}

		public function set wordWrap(value:Boolean):void
		{
			_wordWrap = value;
			_lines = null;
			autoSizeNow();
		}

		public function get multiline():Boolean
		{
			return _multiline;
		}

		public function set multiline(value:Boolean):void
		{
			_multiline = value;
		}

		override public function get width():Number
		{
			return _width * scaleX;
		}

		override public function set width(value:Number):void
		{
			_width = Math.max(0, value);
			_lines = null;
			autoSizeNow();
		}

		override public function get height():Number
		{
			return _height * scaleY;
		}

		override public function set height(value:Number):void
		{
			_height = Math.max(0, value);
		}

		override public function contentRect():Array
		{
			return [0, 0, _width, _height];
		}

		// contentRect without its Array (bounds are asked every frame; audit SINIR_METIN_SES, 2026-11-26)
		override public function contentBox():Boolean
		{
			boxL = 0;
			boxT = 0;
			boxR = _width;
			boxB = _height;
			return true;
		}

		private function autoSizeNow():void
		{
			if (_autoSize == "none")
				return;
			var w:Number = textWidth + 4;
			var h:Number = textHeight + 4;
			if (!_wordWrap) {
				if (_autoSize == "center")
					x += (_width - w) / 2;
				else if (_autoSize == "right")
					x += _width - w;
				_width = w;
			}
			_height = h;
		}

		// ---- layout ------------------------------------------------------------------------------
		private function widthOf(s:String):int
		{
			var w:int = 0;
			var f:String = fontName();
			var size:int = fontSize();
			var spacing:int = _format.letterSpacing == null ? 0 : int(_format.letterSpacing);
			for (var i:int = 0; i < s.length; i++)
				w += TextRender.advance(f, size, s.charCodeAt(i)) + spacing;
			return w;
		}

		private function layout():Array
		{
			if (_lines != null)
				return _lines;
			_lines = [];
			var maxW:Number = _width - 4;
			var paragraphs:Array = _text.split("\r");
			var start:int = 0;
			for (var p:int = 0; p < paragraphs.length; p++) {
				var para:String = paragraphs[p];
				if (!_wordWrap || widthOf(para) <= maxW) {
					_lines.push([start, para.length, widthOf(para)]);
				} else {
					// whole words while they fit; a word longer than the line is broken by characters
					var from:int = 0;
					while (from < para.length) {
						var best:int = -1;
						for (var i:int = from + 1; i <= para.length; i++) {
							if (i == para.length || para.charAt(i) == " ") {
								if (widthOf(para.substring(from, i)) <= maxW)
									best = i;
								else
									break;
							}
						}
						if (best < 0) {
							best = from + 1;
							while (best < para.length && widthOf(para.substring(from, best + 1)) <= maxW)
								best++;
						}
						var line:String = para.substring(from, best);
						_lines.push([start + from, line.length, widthOf(line)]);
						from = best;
						while (from < para.length && para.charAt(from) == " ")
							from++;
					}
				}
				start += para.length + 1;
			}
			return _lines;
		}

		private function lineHeight():int
		{
			var leading:int = _format.leading == null ? 0 : int(_format.leading);
			return TextRender.lineHeight(fontName(), fontSize()) + leading;
		}

		public function get numLines():int
		{
			return layout().length;
		}

		public function get textWidth():Number
		{
			var w:Number = 0;
			var lines:Array = layout();
			for (var i:int = 0; i < lines.length; i++)
				w = Math.max(w, lines[i][2]);
			return w;
		}

		public function get textHeight():Number
		{
			var lines:Array = layout();
			if (_text.length == 0)
				return 0;
			return lines.length * lineHeight();
		}

		public function getLineMetrics(lineIndex:int):TextLineMetrics
		{
			var lines:Array = layout();
			if (lineIndex < 0 || lineIndex >= lines.length)
				throw new RangeError("Error #2006: The supplied index is out of bounds.", 2006);
			var asc:Number = TextRender.ascent(fontName(), fontSize());
			var desc:Number = TextRender.descent(fontName(), fontSize());
			var leading:Number = _format.leading == null ? 0 : Number(_format.leading);
			return new TextLineMetrics(lineX(lines[lineIndex][2]), lines[lineIndex][2], asc + desc + leading, asc, desc, leading);
		}

		public function getLineText(lineIndex:int):String
		{
			var lines:Array = layout();
			if (lineIndex < 0 || lineIndex >= lines.length)
				throw new RangeError("Error #2006: The supplied index is out of bounds.", 2006);
			return _text.substr(lines[lineIndex][0], lines[lineIndex][1]);
		}

		public function getLineLength(lineIndex:int):int
		{
			return getLineText(lineIndex).length;
		}

		public function getLineOffset(lineIndex:int):int
		{
			var lines:Array = layout();
			if (lineIndex < 0 || lineIndex >= lines.length)
				throw new RangeError("Error #2006: The supplied index is out of bounds.", 2006);
			return lines[lineIndex][0];
		}

		public function getLineIndexOfChar(charIndex:int):int
		{
			var lines:Array = layout();
			for (var i:int = lines.length - 1; i >= 0; i--)
				if (charIndex >= lines[i][0])
					return i;
			return -1;
		}

		public function get scrollV():int
		{
			return _scrollV;
		}

		public function set scrollV(value:int):void
		{
			_scrollV = Math.max(1, Math.min(value, maxScrollV));
		}

		public function get maxScrollV():int
		{
			var visible:int = Math.max(1, int((_height - 4) / Math.max(1, lineHeight())));
			return Math.max(1, numLines - visible + 1);
		}

		public function get bottomScrollV():int
		{
			var visible:int = Math.max(1, int((_height - 4) / Math.max(1, lineHeight())));
			return Math.min(numLines, _scrollV + visible - 1);
		}

		public function get maxScrollH():int
		{
			return Math.max(0, int(textWidth + 4 - _width));
		}

		public function setSelection(beginIndex:int, endIndex:int):void
		{
		}

		public function get selectionBeginIndex():int { return 0; }
		public function get selectionEndIndex():int { return 0; }
		public function get caretIndex():int { return 0; }

		private function lineX(lineWidth:Number):Number
		{
			var align:String = _format.align;
			if (align == "center")
				return 2 + Math.floor((_width - 4 - lineWidth) / 2);
			if (align == "right" || align == "end")
				return _width - 2 - lineWidth;
			return 2;
		}

		// ---- drawing -----------------------------------------------------------------------------
		override public function pixelContent():Boolean
		{
			return true;
		}

		override public function renderContent(target:BitmapData, m:Array, ct:Array):void
		{
			if (background)
				fillBox(target, m, ct, 0, 0, _width, _height, backgroundColor);
			if (border) {
				fillBox(target, m, ct, 0, 0, _width, 1, borderColor);
				fillBox(target, m, ct, 0, _height - 1, _width, 1, borderColor);
				fillBox(target, m, ct, 0, 0, 1, _height, borderColor);
				fillBox(target, m, ct, _width - 1, 0, 1, _height, borderColor);
			}
			var lines:Array = layout();
			var lh:int = lineHeight();
			var color:uint = textColor;
			for (var i:int = _scrollV - 1; i < lines.length; i++) {
				var y:Number = 2 + (i - (_scrollV - 1)) * lh;
				if (y > _height)
					break;
				var s:String = _text.substr(lines[i][0], lines[i][1]);
				if (displayAsPassword)
					s = new Array(s.length + 1).join("*");
				TextRender.drawText(target, fontName(), fontSize(), s, lineX(lines[i][2]) - scrollH, y, color,
					m[0], m[1], m[2], m[3], m[4], m[5], ct[0], ct[1], ct[2], ct[3], ct[4], ct[5], ct[6], ct[7]);
			}
		}

		// an axis-aligned box of the field (background, border) into the target
		private static function fillBox(target:BitmapData, m:Array, ct:Array, x:Number, y:Number, w:Number, h:Number, color:uint):void
		{
			var x0:Number = m[0] * x + m[2] * y + m[4];
			var y0:Number = m[1] * x + m[3] * y + m[5];
			var x1:Number = m[0] * (x + w) + m[2] * (y + h) + m[4];
			var y1:Number = m[1] * (x + w) + m[3] * (y + h) + m[5];
			var r:int = Math.max(0, Math.min(255, ((color >> 16) & 255) * ct[0] + ct[4]));
			var g:int = Math.max(0, Math.min(255, ((color >> 8) & 255) * ct[1] + ct[5]));
			var b:int = Math.max(0, Math.min(255, (color & 255) * ct[2] + ct[6]));
			var a:int = Math.max(0, Math.min(255, 255 * ct[3] + ct[7]));
			if (a == 0)
				return;
			var left:int = Math.round(Math.min(x0, x1));
			var top:int = Math.round(Math.min(y0, y1));
			var right:int = Math.round(Math.max(x0, x1));
			var bottom:int = Math.round(Math.max(y0, y1));
			var argb:uint = (uint(a) << 24) | (r << 16) | (g << 8) | b;
			if (a == 255) {
				target.fillRect(new Rectangle(left, top, right - left, bottom - top), argb);
				return;
			}
			for (var py:int = top; py < bottom; py++)
				for (var px:int = left; px < right; px++)
					target.setPixel32(px, py, blend(argb, target.getPixel32(px, py)));
		}

		private static function blend(src:uint, dst:uint):uint
		{
			var sa:Number = (src >>> 24) / 255;
			var da:Number = (dst >>> 24) / 255;
			var oa:Number = sa + da * (1 - sa);
			if (oa <= 0)
				return 0;
			var r:int = Math.round((((src >> 16) & 255) * sa + ((dst >> 16) & 255) * da * (1 - sa)) / oa);
			var g:int = Math.round((((src >> 8) & 255) * sa + ((dst >> 8) & 255) * da * (1 - sa)) / oa);
			var b:int = Math.round(((src & 255) * sa + (dst & 255) * da * (1 - sa)) / oa);
			return (uint(Math.round(oa * 255)) << 24) | (r << 16) | (g << 8) | b;
		}
	}
}
