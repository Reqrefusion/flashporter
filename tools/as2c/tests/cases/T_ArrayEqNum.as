package
{
	// a typed Array against a number or a Boolean (its text read as a number), and XML methods called by name
	// inside an E4X filter: x.item.(text() == "5") (both found 2026-12-02)
	public class T_ArrayEqNum
	{
		public static function run():void
		{
			var five:Array = [5], none:Array = [], two:Array = [1, 2], one:Array = [1], nul:Array = null;
			var n:int = 5, b:Boolean = true;
			trace(five == 5, 5 == five, five == n, five != 5, five == 6);
			trace(none == 0, none == false, none != 0, two == 1, two != 1);
			trace(one == true, one == b, five == b, nul == 0, nul != 0);
			trace(five === 5, five !== 5, none === false);
			var o:Object = five;
			trace(o == 5, o === 5, none == "", two == "1,2");

			var x:XML = <r><i a="1">5</i><i a="2">6</i><j>5</j><k><i>5</i></k></r>;
			trace(x.*.(text() == "5").length(), x.i.(text() == "6").@a, x.i.(text() == 5).length());
			trace(x.*.(name() == "j").toString(), x.*.(localName() != "i").length());
			trace(x.i.(attribute("a") == "2").toString(), String(x.i[0].text()), x.j.text() == "5");
			trace(x.*.(hasOwnProperty("i")).length(), x.*.(child("i") == 5).length());
			trace(x.i.(text() == word()).length());
		}
		private static function word():String { return "6"; }
	}
}
