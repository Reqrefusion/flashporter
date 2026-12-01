// flash.text.engine.TextLine: one line of a TextBlock, measured and drawn as a TextField's text.
package flash.text.engine
{
	import flash.display.DisplayObjectContainer;
	import flash.text.TextField;
	import flash.text.TextFieldAutoSize;
	import flash.text.TextFormat;

	public final class TextLine extends DisplayObjectContainer
	{
		public var rawTextLength:int;
		public var textWidth:Number;
		public var textHeight:Number;
		public var ascent:Number;
		public var descent:Number;
		public var unjustifiedTextWidth:Number;

		public function TextLine(text:String = "", format:ElementFormat = null, width:Number = 1000000)
		{
			super();
			var tf:TextField = new TextField();
			tf.autoSize = TextFieldAutoSize.LEFT;
			if (format != null)
				tf.defaultTextFormat = new TextFormat(format.fontDescription.fontName, format.fontSize, format.color,
					format.fontDescription.fontWeight == "bold", format.fontDescription.fontPosture == "italic");
			tf.text = text;
			rawTextLength = text.length;
			textWidth = unjustifiedTextWidth = tf.textWidth;
			textHeight = tf.textHeight;
			ascent = tf.getLineMetrics(0).ascent;
			descent = tf.getLineMetrics(0).descent;
			addChild(tf);
		}
	}
}
