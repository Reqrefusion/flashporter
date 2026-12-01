package
{
	// An Array made longer by `length = n` has holes: for each and for in do not visit them (AVM2).
	// Flixel 2.55's FlxGroup grows its members this way; the CollisionsDemo walks them with for each.
	public class T_Holes
	{
		public static function run():void
		{
			var a:Array = [];
			a.length = 4;
			a[1] = "b";
			a[3] = "d";
			var seen:String = "";
			for each (var v:String in a)
				seen += v;
			var keys:String = "";
			for (var k:String in a)
				keys += k;
			trace(a.length, seen, keys);
			var objs:Array = [];
			objs.length = 3;
			objs[2] = new T_Holes();
			var n:int = 0;
			for each (var o:T_Holes in objs)
				n++;
			trace(n);
		}
	}
}
