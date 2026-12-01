package
{
	import flash.text.TextField;
	import flash.text.TextFormat;

	// 2026-11-27 (tools/as2c/lib/flash/text/TextField.as set text): the same text set again in the default format
	// changes nothing, so the lines are not laid out again (Flixel's FlxText and the games set it every frame).
	// Setting a text still resets a format given with setTextFormat to the default one, as Flash does, even when
	// the text is the same; and another text is laid out again.
	public class T_TextSameAgain
	{
		public static function run():void
		{
			var t:TextField = new TextField();
			t.width = 200;
			t.text = "Day 12";
			var w0:Number = t.textWidth, h0:Number = t.textHeight;
			t.text = "Day 12";
			trace(t.textWidth == w0, t.textHeight == h0, t.text); // true true Day 12
			t.setTextFormat(new TextFormat(null, 30));
			var h1:Number = t.textHeight;
			trace(h1 > h0); // true: the bigger size
			t.text = "Day 12";
			trace(t.textHeight == h0); // true: the format is the default one again
			t.text = "Day 12 and 13";
			trace(t.textWidth > w0, t.text); // true Day 12 and 13
			t.text = "Day 12";
			trace(t.textWidth == w0); // true
			// an alignment or a colour keeps the lines (FlxText.calcFrame sets them around every draw); a size does not
			t.setTextFormat(new TextFormat(null, null, 0xFF0000, null, null, null, null, null, "center"));
			trace(t.textWidth == w0, t.textHeight == h0); // true true
			t.setTextFormat(new TextFormat(null, 30));
			trace(t.textHeight == h1, t.textWidth > w0); // true true
		}
	}
}
