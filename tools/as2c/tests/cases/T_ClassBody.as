package
{
	// Kingdom (2026-11-14): statements written straight in a class body run once, when the class
	// is set up, in source order with the static variables ("Reed;Castle;" in PlayState.as: a trick
	// to make Flash include those classes). The tool failed to parse them; a { block } there was
	// parsed but its statements were silently left out of the C.
	// Also nested Vector types: the closing ">>" is two ">" (ColorMatrix.as, FlxMatrixblock.as).
	public class T_ClassBody
	{
		public static var log:String = "a";
		Helper;
		{
			log += "b";
		}
		log += "c";

		public static function run():void
		{
			trace(log);
			var v:Vector.<Vector.<int>> = new Vector.<Vector.<int>>();
			v.push(new Vector.<int>());
			v[0].push(7);
			trace(v.length, v[0][0]);
		}
	}
}
