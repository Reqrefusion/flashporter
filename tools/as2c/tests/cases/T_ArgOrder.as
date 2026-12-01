package
{
	// AS3 evaluates call arguments from left to right; C does not promise any order. A later
	// argument that writes a variable read by an earlier one (Flixel's FlxKeyboard:
	// addKey(String.fromCharCode(i), i++)) must see the old value in the earlier argument.
	public class T_ArgOrder
	{
		private static var seen:Array = [];
		private static var counter:int = 0;

		private static function next():int
		{
			return ++counter;
		}

		public static function two(a:*, b:*):String
		{
			return a + "," + b;
		}

		public static function three(a:int, b:int, c:int):String
		{
			return a + "," + b + "," + c;
		}

		public static function run():void
		{
			var i:int = 65;
			trace(two(String.fromCharCode(i), i++), i);
			var j:int = 1;
			trace(three(j, j++, j), j);
			var k:int = 5;
			trace(three(k, k = 9, k), k);
			var n:int = 0;
			trace(three(n + 10, ++n, n * 100), n);
			// a postfix ++ on an Array item / a dynamic property is the OLD value (SharedObject.decode)
			var at:Array = [0];
			trace("abc".charAt(at[0]++), at[0]);
			var o:Object = {n: 5};
			trace(o.n++, o.n, --o.n);
			// a long literal of constants is a C table (List_ofNums / List_ofStrs)
			var big:Array = [-20,17,54,91,128,165,202,-12,25,62,99,136,173,210,-4,33,70,107,144,181,218,4,41,78,115,152,189,226,12,49,86,123,160,197,-17,20,57,94,131,168];
			var words:Array = ["w0","w1","w2","w3","w4","w5","w6","w7","w8","w9","w10","w11","w12","w13","w14","w15","w16","w17","w18","w19","w20","w21","w22","w23","w24","w25","w26","w27","w28","w29","w30","w31","w32","w33"];
			trace(big.length, big[0], big[39], words.length, words[33]);
			// calls are effects too: FlxCollisions' new FlxSprite(FlxG.random() * 40, FlxG.random() * 30)
			// put the blocks elsewhere on the 3DS (GCC) than on the PC (MSVC)
			counter = 0;
			trace(two(next(), next()), three(next(), next(), next()));
			var box:Array = [next(), next()];
			trace(box[0], box[1], new AO_Pair(next(), next()).text);
			trace(next() > 0 && two(next(), next()) != "", counter);
		}
	}
}
