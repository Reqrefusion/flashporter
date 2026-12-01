package
{
	import org.flixel.*;

	// The document class of a Flixel game extends FlxGame and only calls super(width, height,
	// FirstState, zoom, ...). The engine's FlxGame is made by FlxGame_new() and takes the first
	// state as a "new state" function, not as a class (the tool wrote FlxGame_ctor, which does not
	// exist: found in the Path Finding demo, 2026-11-14).
	public class T_Game
	{
		public static function run():void
		{
			var game:FlxGame = new DocGame();
			trace(game != null, FlxG.width, FlxG.height, DocGame.VERSION);
		}
	}
}
