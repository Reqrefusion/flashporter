package
{
	import flash.text.TextField;

	// 2026-12-05 (tools/as2c/texts.py, port/texts.json): a game's texts as the port shows them, word for word.
	// "code" (tests/texts.json): a string of the code that is wholly a "was" text, also one written in literal
	// pieces, becomes its "now" text; a part of a longer string, and the same text in a class the entry does not
	// name ("in"), stay. "screen" (the test main's table, as3rt.c NativeText_screen): a text made at run time that
	// is wholly a "was" text is shown as its "now" text by TextField; anything else as it is.
	public class T_PortTexts
	{
		public static function run():void
		{
			trace("PRESS SPACE"); // PRESS A
			trace("PRESS SPACE" == "PRESS A"); // true: both literals are the new text
			trace("PRESS SPACE NOW"); // PRESS SPACE NOW: only the whole string
			trace(T_PortTextsOther.text()); // PRESS SPACE: another class
			trace("SPACE " + "BAR TO START"); // PRESS START
			var k:String = "SPACE ";
			trace(k + "BAR TO START"); // SPACE BAR TO START: made at run time
			trace("Hit \"Z\"\nto jump"); // Hit "A" / to jump

			var t:TextField = new TextField();
			var made:String = "SCREEN ";
			t.text = made + "WAS";
			trace(t.text); // SCREEN NOW
			t.text = made + "WAS!";
			trace(t.text); // SCREEN WAS!
			t.htmlText = "SCREEN WAS";
			trace(t.text); // SCREEN NOW
		}
	}
}

class T_PortTextsOther
{
	public static function text():String
	{
		return "PRESS SPACE";
	}
}
