package
{
	// 2026-11-27: AVM2's + concatenates only when an operand IS a string at run time. A null String plus an
	// UNTYPED value holding a number is a number addition (null -> 0). Flixel 1.x's FlxTilemap.arrayToCSV
	// starts with `var csv:String = null; csv += Data[0]` (Data an Array): "26", not "null26", which parsed
	// as 0 and dropped the first tile of Robot Wants Kitty's title map (the top-left tile went black while it
	// was partly on the screen). The typed-number case was fixed before (T_ArrayToCSV-like, Anodyne).
	public class T_StrNullAny
	{
		public static function run():void
		{
			var a:Array = [26, "x", true, null, undefined, 2.5];
			var s:String = null;
			s += a[0];
			trace(s);                 // 26
			var t:String = null;
			t += a[1];
			trace(t);                 // nullx
			var u:String = null;
			u += a[2];
			trace(u);                 // 1
			var v:String = null;
			v += a[3];
			trace(v);                 // 0
			var w:String = null;
			w += a[4];
			trace(w);                 // NaN
			var x:String = "a";
			x += a[0];
			trace(x);                 // a26
			var y:String = null;
			trace(y + a[5], a[5] + y); // 2.5 2.5
			trace(a[1] + y, a[0] + "b"); // xnull 26b
			var csv:String = null;
			for (var i:int = 0; i < 3; i++)
				csv += (i == 0 ? a[0] : ", " + a[0]); // an untyped first part, then strings
			trace(csv);               // 26, 26, 26
		}
	}
}
