package
{
	import flash.display.BitmapData;
	import flash.geom.ColorTransform;
	import flash.text.TextField;
	import flash.text.TextFormat;

	// Code scan 2026-11-27 KS-55 / KS-60, checked through the library's TextField: a text format with font null,
	// and a text drawn with a ColorTransform (red offset). KS-60 was in flash/text.c's BitmapData_drawTextField,
	// which nothing called (removed). KS-55: font_get takes null as "system" now, but the library's TextField
	// does not hand it null (a null font in a TextFormat keeps the field's font). A regression test, not a
	// proof of a fix.
	public class T_ScanText
	{
		public static function run():void
		{
			var tf:TextField = new TextField();
			tf.width = 60;
			tf.height = 20;
			tf.defaultTextFormat = new TextFormat(null, 8, 0x000000);
			tf.text = "HH";
			trace(tf.textWidth > 0);
			var b:BitmapData = new BitmapData(60, 20, true, 0);
			b.draw(tf, null, new ColorTransform(0, 0, 0, 1, 255, 0, 0, 0));
			var found:String = "none";
			for (var y:int = 0; y < 20 && found == "none"; y++)
				for (var x:int = 0; x < 60 && found == "none"; x++)
					if ((b.getPixel32(x, y) >>> 24) == 255)
						found = b.getPixel(x, y).toString(16);
			trace(found);
		}
	}
}
