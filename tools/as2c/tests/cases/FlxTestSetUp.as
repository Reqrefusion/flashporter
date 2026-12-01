package
{
	import flash.display.Sprite;
	import org.flixel.*;

	// The tests have Flixel 2.55 translated as a game's own (tools/flixel_src), but no FlxGame: this is the
	// part of FlxG.init (FlxGame's constructor) that does not need one, in its order. run_tests.py's PC
	// main and main_3ds.c call it before every test. (Before the split from flixel-3ds, 2026-11-27, the
	// tests ran on the engine's C Flixel, which set itself up.)
	public class FlxTestSetUp
	{
		public static function setUp():void
		{
			FlxG.width = 320;
			FlxG.height = 240;
			FlxG.mute = false;
			FlxG.sounds = new FlxGroup();
			FlxG.clearBitmapCache();
			if (FlxG.flashGfxSprite == null)
			{
				FlxG.flashGfxSprite = new Sprite();
				FlxG.flashGfx = FlxG.flashGfxSprite.graphics;
			}
			FlxG.cameras = new Array();
			FlxG.plugins = new Array();
			FlxG.levels = new Array();
			FlxG.scores = new Array();
			FlxG.visualDebug = false;
			FlxG.worldBounds = new FlxRect(-1000, -1000, 4000, 4000); // FlxG.overlap needs it
			FlxG.worldDivisions = 6;
		}
	}
}
