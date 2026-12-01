package
{
	import org.flixel.FlxObject;

	// T_Flixel: fields a game adds to Flixel, with initial values (Anodyne: FlxSprite.sfx = {}). With the
	// game's own Flixel translated they are ordinary fields of its Flixel classes; here on a subclass, as
	// the tests' Flixel is the standard 2.55 (tools/flixel_src)
	public class TF_Object extends FlxObject
	{
		public var tag:String = "none";
		public var sfx:Object = {};

		public function TF_Object(X:Number = 0, Y:Number = 0, Width:Number = 0, Height:Number = 0)
		{
			super(X, Y, Width, Height);
		}
	}
}
