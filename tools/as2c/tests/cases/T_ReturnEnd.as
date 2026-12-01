// a function with a return type whose code runs off the end returns undefined, converted to the type
// (as2c emit.py end_return; The Blocks Cometh's blockCollidePlayer():* crashed the C without it)
public class T_ReturnEnd
{
	private static var hits:int = 0;

	private static function any(a:Boolean):*
	{
		if (a)
			hits++;
	}

	private static function anInt(a:Boolean):int
	{
		if (a)
			return 5;
	}

	private static function aNumber():Number
	{
		hits++;
	}

	private static function aBool():Boolean
	{
		hits++;
	}

	private static function aString():String
	{
		hits++;
	}

	public static function run():void
	{
		trace(any(true), any(false), hits);
		trace(anInt(true), anInt(false));
		trace(aNumber(), aBool(), aString());
		var r:* = any(true);
		trace(r === undefined, r ? "yes" : "no");
	}
}
