// flash.text.engine.TextBlock: lines of text (the Flash Text Engine). A line is measured and drawn
// with the same text renderer as TextField (TextLine).
package flash.text.engine
{
	public final class TextBlock
	{
		public var content:TextElement;
		public var firstLine:TextLine;
		public var lastLine:TextLine;
		private var at:int = 0;

		public function TextBlock(content:TextElement = null)
		{
			this.content = content;
		}

		public function createTextLine(previousLine:TextLine = null, width:Number = 1000000, lineOffset:Number = 0, fitSomething:Boolean = false):TextLine
		{
			if (content == null || content.text == null)
				return null;
			if (previousLine == null)
				at = 0;
			if (at >= content.text.length)
				return null;
			var line:TextLine = new TextLine(content.text.substr(at), content.elementFormat, width);
			at += line.rawTextLength;
			if (firstLine == null)
				firstLine = line;
			lastLine = line;
			return line;
		}

		public function releaseLines(first:TextLine, last:TextLine):void
		{
			firstLine = lastLine = null;
			at = 0;
		}
	}
}
