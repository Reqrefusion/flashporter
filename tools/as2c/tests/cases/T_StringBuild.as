// s += ... in a loop (as2c AS3_CAT_OWN: a local that only `=`, `+=` and `return` use grows in place) and
// the cases where it must NOT grow in place: the old string kept by someone else.
public class T_StringBuild
{
	// Flixel's FlxTilemap.arrayToCSV: starts null, a number first (null + 4 is 4, not "null4")
	private static function csv(data:Array, width:int):String
	{
		var out:String;
		for (var i:int = 0; i < data.length; i++) {
			var index:int = data[i];
			if (i == 0)
				out += index;
			else if (i % width == 0)
				out += "\n" + index;
			else
				out += ", " + index;
		}
		return out;
	}

	private static function big(n:int):String
	{
		var s:String = "";
		for (var i:int = 0; i < n; i++)
			s += String.fromCharCode(97 + i % 26);
		return s;
	}

	// reset in the middle: the next += starts a new string
	private static function reset():String
	{
		var s:String = "ab";
		s += "c";
		s = "x";
		s += "y";
		return s;
	}

	// the string is read by something else: no growing in place (the copy must stay as it was)
	private static function aliased():Array
	{
		var s:String = "a";
		s += "b";
		var keep:String = s;
		s += "c";
		s += "d";
		return [keep, s];
	}

	// two calls: each has its own string, the first result must not change
	private static function piece(c:String):String
	{
		var s:String = "<";
		s += c;
		s += ">";
		return s;
	}

	public static function run():void
	{
		trace(csv([4, 5, 6, 7, 8, 9], 3));
		var b:String = big(5000);
		trace(b.length, b.substr(0, 30), b.substr(4990));
		trace(reset());
		var a:Array = aliased();
		trace(a[0], a[1]);
		var p1:String = piece("1");
		var p2:String = piece("2");
		trace(p1, p2, p1 + p2);
	}
}
