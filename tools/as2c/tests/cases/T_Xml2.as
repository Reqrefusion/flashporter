package
{
	// The XML pattern of Anodyne's Registry.embed2saveXML / PlayState.initXML: objects of a level
	// sorted into <grid> nodes by position, then looked up by attribute.
	public class T_Xml2
	{
		public static function run():void
		{
			var embed:XML = new XML("<level><map name=\"BEDROOM\" type=\"Stateless\"><Slime x=\"10\" y=\"20\"/><Door x=\"170\" y=\"5\" frame=\"2\"/><Slime x=\"175\" y=\"30\"/></map></level>");
			var out:XML = <root> </root>;
			var map:XML;
			var o:XML;
			var grid:XML;
			var x:int;
			var gx:int;
			for each (map in embed.map) {
				var newMap:XML = <map/>;
				newMap.@name = map.@name;
				newMap.@type = map.@type;
				for each (o in map.*) {
					x = parseInt(o.@x);
					gx = x / 160;
					if (o.name() == "Door") {
						trace("door frame", parseInt(o.@frame));
					}
					var found:Boolean = false;
					for each (grid in newMap.grid) {
						if (grid.@grid_x == gx.toString()) {
							grid.appendChild(o);
							found = true;
							break;
						}
					}
					if (!found) {
						grid = <grid/>;
						grid.@grid_x = gx.toString();
						grid.appendChild(o);
						newMap.appendChild(grid);
					}
				}
				if (newMap.@type == "Stateless") out.appendChild(newMap);
			}
			trace(out.map.length(), out.map.@name, out.map[0].grid.length());
			var picked:XML = null;
			for each (map in out.map) {
				if (map.@name == "BEDROOM") {
					picked = map;
					break;
				}
			}
			trace(picked != null);
			var g1:XML = null;
			for each (grid in picked.grid) {
				if (grid.@grid_x == (1).toString()) {
					g1 = grid;
					break;
				}
			}
			trace(g1.child("*").length(), g1.child("*")[0].name(), g1.child("*")[1].@y);
			trace(g1.children().length(), g1.*.length());
		}
	}
}
