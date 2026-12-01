package
{
	import flash.events.Event;
	import flash.events.EventDispatcher;

	// arguments.length counts the arguments PASSED, not the declared parameters; U+0000 is a character
	// of a String; addEventListener(type, null) throws TypeError #2007 (2026-11-22).
	public class T_ArgsNul
	{
		private static function count(a:int, b:int = 7, c:String = "x"):int
		{
			return arguments.length;
		}

		private static function countRest(a:int, ...rest):int
		{
			return arguments.length;
		}

		public static function run():void
		{
			trace(count(1), count(1, 2), count(1, 2, "y"), countRest(1), countRest(1, 2, 3));

			var z:String = "a\u0000b";
			trace(z.length, z.charCodeAt(1), z.charAt(2), z.indexOf("b"));
			var y:String = "x" + String.fromCharCode(0) + "y";
			trace(y.length, y.charCodeAt(1), y.substring(2), y == "x\u0000y");
			trace(z.split("\u0000").length, (z + z).length, z.substr(1, 1).length, z.substr(1, 1).charCodeAt(0));

			var d:EventDispatcher = new EventDispatcher();
			try {
				d.addEventListener(Event.CHANGE, null);
				trace("accepted");
			} catch (e:TypeError) {
				trace("TypeError", e.errorID);
			}
			trace(d.hasEventListener(Event.CHANGE));
		}
	}
}
