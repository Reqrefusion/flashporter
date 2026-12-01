package
{
	// arguments, Function.length, `as` with the basic types, `this` inside a function expression
	// called with call / apply. Expected values: AVM2 rules (arguments holds what was passed;
	// Function.length counts the declared parameters without ...rest; `x as int` is x when
	// x is an int value, else null; a function expression's `this` is the thisArg of call / apply).
	// Not tested (a known difference, README): count(1) gives 2 here, 1 in AVM2 (the caller fills
	// in the default, so the callee cannot tell it was left out).
	public class T_Functions
	{
		public var tag:String = "obj";

		public static function count(a:int, b:int = 7, ...rest):int
		{
			return arguments.length;
		}

		public static function second(a:*, b:*):*
		{
			return arguments[1];
		}

		public static function sum(...rest):Number
		{
			var t:Number = 0;
			for (var i:int = 0; i < arguments.length; i++)
				t += arguments[i];
			return t;
		}

		public static function run():void
		{
			trace(count(1, 2), count(1, 2, 3, 4), second("x", "y"), sum(1, 2, 3.5));
			var f:Function = function(p:int, q:String):void {};
			var g:Function = count;
			trace(f.length, g.length, sum.length);
			trace(3 as int, 3.5 as int, "a" as Number, 3 as Number, 5 as String, "s" as String, true as Boolean, -1 as uint);
			var o:T_Functions = new T_Functions();
			var who:Function = function():String { return this.tag; };
			trace(who.call(o), who.apply(o, []));
			// `new int(x)` is the value int(x) (Anodyne's FRESteamWorks: new int(event.code))
			trace(new int("42") + 1, new String(5), new Number("2.5"), new Boolean(1), new uint(-1), new int());
			var k:Class = T_Functions;
			var notK:* = o;
			trace(k is Class, notK is Class, 3 is Class);
			// a method compared with null (Level Up's Boot: if (init != null) init())
			trace(count != null, count == null, null == sum);
			// Math functions as values (Level Up's GathTilemap: this.floor = Math.floor)
			var fl:Function = Math.floor;
			var mx:Function = Math.max;
			trace(fl(2.7), fl(-2.5), mx(3, 9));
		}
	}
}
