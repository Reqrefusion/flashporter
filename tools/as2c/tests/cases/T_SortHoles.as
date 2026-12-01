package
{
	// Flixel's FlxGroup.sort (Anodyne: sortables.sort("y_bottom")) on a members Array that was grown with
	// `members.length = n`: the new slots are undefined, and Array.sort puts undefined last WITHOUT
	// calling the compare function (Flash). Reading a field of an undefined slot would fail.
	public class T_SortHoles
	{
		public static function run():void
		{
			var a:Array = [{y: 3}, {y: 1}];
			a.length = 5;
			var calls:int = 0;
			a.sort(function(p:Object, q:Object):int { calls++; return p.y < q.y ? -1 : (p.y > q.y ? 1 : 0); });
			trace(a.length, a[0].y, a[1].y, a[2], a[4]);
			trace(calls > 0);
		}
	}
}
