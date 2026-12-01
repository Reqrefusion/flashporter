package
{
	import org.flixel.*;

	// function values given to the engine as callbacks: an instance method with the callback's
	// own signature, a STATIC function, and one whose parameters are untyped (*). Anodyne's
	// TileData.conveyer(tile:FlxTile, o:*) is the last kind: the engine must not call it as
	// fn(self, a, b) directly (the arguments would be shifted).
	public class T_Callbacks
	{
		public var hits:int = 0;

		public function onHit(a:FlxObject, b:FlxObject):void
		{
			hits++;
		}

		public static var staticHits:int = 0;
		public static var lastX:Number = 0;

		public static function onStatic(a:FlxObject, b:FlxObject):void
		{
			staticHits++;
			lastX = b.x;
		}

		public static function onUntyped(a:FlxObject, o:*):void
		{
			lastX = o.x + 100;
		}

		public static function run():void
		{
			var a:FlxObject = new FlxObject(0, 0, 10, 10);
			var b:FlxObject = new FlxObject(5, 5, 10, 10);
			var t:T_Callbacks = new T_Callbacks();
			trace(FlxG.overlap(a, b, t.onHit));
			trace(t.hits);
			FlxG.overlap(a, b, onStatic);
			trace(staticHits, lastX);
			FlxG.overlap(a, b, onUntyped);
			trace(lastX);
			var f:Function = onStatic;
			trace(f == onStatic, f == onUntyped);
		}
	}
}
