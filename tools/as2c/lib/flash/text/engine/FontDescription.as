package flash.text.engine
{
	public final class FontDescription
	{
		public var fontName:String;
		public var fontWeight:String;
		public var fontPosture:String;
		public var fontLookup:String;
		public var renderingMode:String = "cff";
		public var cffHinting:String = "horizontalStem";

		public function FontDescription(fontName:String = "_serif", fontWeight:String = "normal", fontPosture:String = "normal",
			fontLookup:String = "device", renderingMode:String = "cff", cffHinting:String = "horizontalStem")
		{
			this.fontName = fontName;
			this.fontWeight = fontWeight;
			this.fontPosture = fontPosture;
			this.fontLookup = fontLookup;
			this.renderingMode = renderingMode;
			this.cffHinting = cffHinting;
		}

		public static function isFontCompatible(fontName:String, fontWeight:String, fontPosture:String):Boolean { return false; }
		public static function isDeviceFontCompatible(fontName:String, fontWeight:String, fontPosture:String):Boolean { return true; }
	}
}
