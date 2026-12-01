package
{
	// String positions count UTF-16 code units, as AS3 does: a character outside the BMP (an emoji,
	// U+1F600) is two units, a surrogate pair. The runtime keeps strings as UTF-8; its positions must
	// still be AS3's (2026-11-22): length, charAt, charCodeAt, indexOf, substr, substring, slice,
	// split, fromCharCode of a pair.
	public class T_Utf16
	{
		public static function run():void
		{
			var s:String = "a😀bç中z";
			trace(s.length);
			trace(s.charCodeAt(0), s.charCodeAt(1), s.charCodeAt(2), s.charCodeAt(3), s.charCodeAt(4), s.charCodeAt(5), s.charCodeAt(6));
			trace(s.charAt(3), s.charAt(4), s.charAt(6));
			trace(s.indexOf("b"), s.indexOf("ç"), s.lastIndexOf("z"), s.indexOf("😀"));
			trace(s.substr(3, 2), s.substring(4, 7), s.slice(-2));
			trace(s.substring(1, 3) == "😀", s.substring(1, 3).length);
			var parts:Array = s.split("b");
			trace(parts.length, parts[0].length, parts[1].length);
			var pair:String = String.fromCharCode(0xD83D, 0xDE00);
			trace(pair.length, pair == "😀", ("x" + pair + "y").indexOf("y"));
			trace(s.search("z"), s.toUpperCase().indexOf("Z"));
			var r:String = "";
			for (var i:int = 0; i < s.length; i++)
				r += s.charCodeAt(i).toString(16) + " ";
			trace(r);
			// a position between the two halves: lone surrogates, joined again by +
			var hi:String = s.charAt(1), lo:String = s.charAt(2);
			trace(hi.length, hi.charCodeAt(0), lo.charCodeAt(0), hi + lo == "😀", (hi + lo).length);
			trace(s.substring(2).charCodeAt(0), s.substring(0, 2).charCodeAt(1), s.substring(0, 2) + s.substring(2) == s);
			var built:String = "";
			for (var j:int = 0; j < s.length; j++)
				built += s.charAt(j);
			trace(built == s, built.length);
			// the same text written with escapes: \uHHHH (a pair is one character), \xHH
			var e:String = "a\uD83D\uDE00b\u00E7\u4E2D\x7A";
			trace(e == s, e.length, "\x41\u0042" == "AB", "\uD83D".length, "\uD83D" + "\uDE00" == e.substr(1, 2));
		}
	}
}
