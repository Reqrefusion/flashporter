package
{
	// Whole numbers as strings: printed directly, 0..1023 shared (as3rt.c as3_num_str, 2026-11-22:
	// Snailiad's mini map names 137 000 animations "0".."239"). The edges: negative, -0, past 1023,
	// uint and int limits, 2^53 and above, 1e21 (exponent from there), and fractions still the slow way.
	public class T_IntStr
	{
		public static function run():void
		{
			trace(String(0), String(7), String(1023), String(1024), String(-5), String(-0), String(-1023));
			trace(String(4294967295), String(9007199254740991), String(9007199254740992), String(1e21), String(123456789012));
			trace(int.MAX_VALUE + "", (-2147483648) + "", 1e20 + "", (100 + 0.5) + "", String(2.5));
			var a:String = String(42);
			var b:String = String(42);
			trace(a == b, a + b, a.length);
			var arr:Array = [];
			for (var i:int = 0; i < 3; i++)
				arr.push(i.toString());
			trace(arr.join("|"), (255).toString(16), (1023).toString(2));
		}
	}
}
