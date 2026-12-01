package
{
	import org.flixel.*;

	// Things Kingdom's code does that the tool got wrong (2026-11-14):
	//  - a local variable named like a C math function (ColorMatrix: var cos, sin = Math.cos(...))
	//  - String.match with a RegExp literal (PlayState: parseInt(s.match(/D(\d+)/)[1]))
	//  - `new Array()` stored in an array field of an engine class (Citizen: _animations = new Array())
	//  - throw new Error("...") (FlxInputText)
	public class T_Kingdom
	{
		private static function fail(mode:int):void
		{
			throw new Error("unknown mode (" + mode + ")");
		}

		public static function run():void
		{
			var cos:Number;
			var sin:Number;
			var a:Number = 0;
			cos = Math.cos(a);
			sin = Math.sin(a);
			trace(cos, sin);

			var s:String = "D12A3X405";
			trace(parseInt(s.match(/D(\d+)/)[1]), parseInt(s.match(/X(\d+)/)[1]));

			var g:FlxGroup = new FlxGroup();
			g.add(new FlxObject(1, 2));
			trace(g.members.length);
			g.members = new Array();
			trace(g.members.length);

			// Array methods called on an untyped value (Castle.morph: ARCHER_POSITIONS[i].slice())
			var nested:Array = [[1, 2], [3]];
			var copy:Array = nested[0].slice();
			copy.push(9);
			trace(nested[0].length, copy.length, nested[1].concat([4, 5]).length, nested[0].reverse()[0]);
			nested[1].unshift(0);
			trace(nested[1][0], nested[1].length);
		}
	}
}
