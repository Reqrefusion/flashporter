// flash.text.Font: the fonts the program has. The console's text is drawn with the game's embedded
// fonts and one built-in face; enumerateFonts lists the fonts registered with registerFont.
package flash.text
{
	public class Font
	{
		private static var registered:Array = [];

		public var fontName:String;
		public var fontStyle:String = "regular";
		public var fontType:String = "embedded";

		public function Font()
		{
		}

		public static function enumerateFonts(enumerateDeviceFonts:Boolean = false):Array
		{
			return registered.slice();
		}

		public static function registerFont(font:Class):void
		{
			var f:Font = new font() as Font;
			if (f != null)
				registered.push(f);
		}

		public function hasGlyphs(str:String):Boolean { return true; }
	}
}
