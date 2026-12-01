package
{
	// Texts the runtime builds piece by piece (as3rt.c StrBuf): String.fromCharCode with many codes
	// (Base64Encoder.drain: fromCharCode.apply(null, codes)), a replace of every match, XML written out.
	// Each copied everything so far for every piece; Snailiad's save made ~2200 strings of ~5 KB in one
	// frame and the 3DS ran out of memory (2026-11-22). The texts must be the same as before.
	public class T_StrBuild
	{
		public static function run():void
		{
			var codes:Array = [];
			for (var i:int = 0; i < 5000; i++)
				codes.push(65 + i % 26);
			var s:String = String.fromCharCode.apply(null, codes);
			trace(s.length, s.substr(0, 5), s.substr(4995, 5));
			// a surrogate pair given as two codes is one character (4 bytes in UTF-8)
			var e:String = String.fromCharCode(0x41, 0xD83D, 0xDE00, 0x42);
			trace(e.length, e.charCodeAt(1).toString(16), e.charCodeAt(2).toString(16));
			// every match replaced
			var r:String = "a-b-c-d".replace(/-/g, "+");
			trace(r, "x.y.z".replace(".", "!"));
			// XML: escaped text and attributes, children on their own lines
			var x:XML = <root a="1&amp;2"><v n="x">t&lt;u</v><w/></root>;
			for (var k:int = 0; k < 300; k++)
				x.appendChild(<item id={k}>{"v" + k}</item>);
			var out:String = x.toXMLString();
			trace(out.length, out.substr(0, 18));
			trace(x.item.length(), x.item[299].toXMLString());
		}
	}
}
