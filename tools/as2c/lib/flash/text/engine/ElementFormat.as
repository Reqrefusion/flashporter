package flash.text.engine
{
	public final class ElementFormat
	{
		public var fontDescription:FontDescription;
		public var fontSize:Number;
		public var color:uint;
		public var alpha:Number = 1;
		public var trackingRight:Number = 0;
		public var locale:String = "en";

		public function ElementFormat(fontDescription:FontDescription = null, fontSize:Number = 12, color:uint = 0)
		{
			this.fontDescription = fontDescription != null ? fontDescription : new FontDescription();
			this.fontSize = fontSize;
			this.color = color;
		}
	}
}
