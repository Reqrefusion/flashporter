package
{
	// 2026-11-26 (as3rt.c): split writes its pieces straight into a list made at its size, the pieces
	// "0".."4095" are the shared number strings, and Number() of a shared one is read from where it is.
	// Every other piece and number reads as before.
	public class T_SplitNumbers
	{
		public static function run():void
		{
			var a:Array = "0,7,187,4095,4096,007,-3,1.5,,x y,12".split(",");
			trace(a.length, a.join("|"));
			var sum:Number = 0;
			for (var i:int = 0; i < a.length; i++)
				sum += Number(a[i]) || 0;
			trace("numbers", Number(a[0]), Number(a[3]), Number(a[4]), Number(a[5]), Number(a[6]), Number(a[7]), Number(a[8]), Number(a[9]), sum);
			var s:String = String(123);
			trace("inside", s.substr(1), Number(s.substr(1)), Number(s.substring(2)), int(s.charAt(0)));
			trace("to string", String(0), String(-0), String(4095), String(4096), String(2.5), (77).toString(), String(1e21));
			trace("limit", "1,2,3,4".split(",", 2).join("|"), "1,2,3".split(",", 0).length, "a,,b,".split(",").length);
			trace("long separator", "10::20::::30".split("::").join("|"), "x--y".split("--").length);
			trace("no separator", "abc".split("").join("."), "abc".split("z").length, "".split(",").length);
			var rows:Array = "1,2\n3,4\n".split("\n");
			var cells:Array = [];
			for each (var row:String in rows)
				for each (var c:String in row.split(","))
					cells.push(int(c));
			trace("csv", rows.length, cells.join(" "));
			trace("equal", a[1] == "7", a[3] == String(4095), a[5] == "7", a[5] == "007");
		}
	}
}
