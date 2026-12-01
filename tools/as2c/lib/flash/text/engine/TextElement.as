package flash.text.engine
{
	public final class TextElement
	{
		public var text:String;
		public var elementFormat:ElementFormat;

		public function TextElement(text:String = null, elementFormat:ElementFormat = null)
		{
			this.text = text;
			this.elementFormat = elementFormat;
		}
	}
}
