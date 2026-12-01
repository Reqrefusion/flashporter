package
{
	import org.flixel.*;

	// FlxTilemap.findPath / ray (Flixel 2.55; added to the engine for the Path Finding demo,
	// 2026-11-14). A 4x3 map of 10 px tiles with a wall row in the middle:
	//     0,0,0,0
	//     1,1,1,0
	//     0,0,0,0
	// The way from the top-left tile to the bottom-left tile goes round the end of the wall;
	// simplifyPath keeps only the corners. No diagonal step cuts the corner of a wall.
	public class T_Path
	{
		[Embed(source = "pics/tiles.png")] private static var Tiles:Class;

		private static function show(path:FlxPath):String
		{
			var s:String = "" + path.nodes.length;
			for (var i:int = 0; i < path.nodes.length; i++)
				s += " " + (path.nodes[i] as FlxPoint).x + "," + (path.nodes[i] as FlxPoint).y;
			return s;
		}

		public static function run():void
		{
			var map:FlxTilemap = new FlxTilemap();
			map.loadMap("0,0,0,0\n1,1,1,0\n0,0,0,0", Tiles, 10, 10);
			trace(map.widthInTiles, map.heightInTiles);
			trace(show(map.findPath(new FlxPoint(5, 5), new FlxPoint(5, 25))));
			// the result point of a blocked ray: where it enters the wall
			var hit:FlxPoint = new FlxPoint();
			trace(map.ray(new FlxPoint(5, 5), new FlxPoint(5, 25), hit), hit.x, hit.y);
			trace(map.ray(new FlxPoint(5, 5), new FlxPoint(35, 5)));
			// close the gap: no way any more
			map.setTile(3, 1, 1);
			trace(map.findPath(new FlxPoint(5, 5), new FlxPoint(5, 25)) == null);
			// start on a wall
			trace(map.findPath(new FlxPoint(5, 15), new FlxPoint(5, 25)) == null);
		}
	}
}
