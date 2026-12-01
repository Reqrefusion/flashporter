// Positions in long strings (as3rt.c str_info: the length and "all ASCII" of a long string are kept, a
// position is then its byte offset). ASCII and not, a string that grows in place after it was measured
// (AS3_CAT_OWN), and a parser that walks a long string with charAt / indexOf / substring (Anodyne's save
// file was quadratic before).
public class T_LongString
{
	private static function build(n:int, extra:String):String
	{
		var s:String = "";
		for (var i:int = 0; i < n; i++)
			s += String.fromCharCode(97 + i % 26) + (i % 50 == 49 ? extra : "");
		return s;
	}

	private static function walk(s:String):int
	{
		// count the fields "k:v;" the way a hand-written parser does
		var at:int = 0, n:int = 0;
		while (at < s.length) {
			var colon:int = s.indexOf(":", at);
			var semi:int = s.indexOf(";", colon);
			if (colon < 0 || semi < 0)
				break;
			var key:String = s.substring(at, colon);
			var value:String = s.substr(colon + 1, semi - colon - 1);
			if (key.charAt(0) == "k" && value.length > 0)
				n++;
			at = semi + 1;
		}
		return n;
	}

	public static function run():void
	{
		var a:String = build(3000, "");
		trace(a.length, a.charAt(0), a.charAt(100), a.charAt(2999), a.charAt(3000) == "");
		trace(a.indexOf("xyz", 2000), a.lastIndexOf("abc"), a.substring(2990, 3000), a.substr(1000, 5));
		var u:String = build(3000, "é€");
		trace(u.length, u.charAt(49), u.charAt(50), u.charAt(51), u.charAt(52), u.charAt(3100));
		trace(u.indexOf("€", 60), u.lastIndexOf("é"), u.substring(3110, 3120), u.substr(48, 5));
		// grows in place after it was measured
		var g:String = "";
		for (var i:int = 0; i < 200; i++)
			g += "0123456789";
		trace(g.length, g.charAt(1999));
		g += "étail";
		trace(g.length, g.charAt(2000), g.charAt(2004), g.indexOf("tail"));
		var rec:String = "";
		for (i = 0; i < 4000; i++)
			rec += "k" + i + ":" + (i * 7) + ";";
		trace(walk(rec), rec.length);
	}
}
