package
{
	import org.flixel.*;

	public class DocGame extends FlxGame
	{
		// Kingdom's king.as: a static constant and a statement after super(...)
		public static const VERSION:String = 'v1.1.3';

		public function DocGame()
		{
			super(160, 120, DocState, 2, 30, 30, false);
			trace("made " + VERSION, FlxG.width);
		}
	}
}
