package
{
	// 2026-12-04: the numbers of a map's row with spaces around them (as3rt.c as3_split_nums; Level Up!'s map)
	public class T_SplitSpaces
	{
		private static function row(text:String, sep:String = null):String
		{
			var a:Array = text.split(",");
			var out:String = a.length + ":";
			for (var i:int = 0; i < a.length; i++)
			{
				out += " " + Number(a[i]);
			}
			return out;
		}

		private static function tabs(text:String):String
		{
			var a:Array = text.split("\t");
			var out:String = a.length + ":";
			for (var i:int = 0; i < a.length; i++)
			{
				out += " " + int(a[i]);
			}
			return out;
		}

		public static function run():void
		{
			trace(row("\n \t \t232,17 , 5\r\n"), "|", row(" , ,1,"), "|", row("  "), "|", row(""));
			trace(row(" -3, - 3,1 2"), "|", row("4 , 40000"), "|", row(" 1.5 ,2"), "|", row("3, x"), "|", row(" 007 , 0x10"));
			trace(tabs("1\t 2 \t\t3\r"), "|", tabs("\t"), "|", tabs(" 9"));
		}
	}
}
