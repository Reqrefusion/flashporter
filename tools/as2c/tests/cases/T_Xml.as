package
{
	// XML and E4X: attributes, child lists, descendants, filters, changing attributes
	public class T_Xml
	{
		public static function run():void
		{
			var x:XML = new XML("<root a=\"1\"><item id=\"x\" v=\"5\"/><item id=\"y\" v=\"7\"><sub>hi</sub></item></root>");
			trace(x.@a);
			trace(x.item.length());
			trace(x.item[1].@id);
			trace(x..sub.length(), x..sub[0]);
			var total:int = 0;
			for each (var it:XML in x.item) total += int(it.@v);
			trace(total);
			var f:XMLList = x.item.(@id == "y");
			trace(f.length(), f[0].@v);
			x.item[0].@v = "9";
			trace(x.item[0].@v);
			trace(x.item[0].toXMLString());
			var lit:XML = <map name="m"> </map>;
			lit.appendChild(<cell n="1"/>);
			trace(lit.cell.length(), lit.@name);
			var c:XML = lit.cell[0];
			c.setName("room");
			trace(lit.room.length(), lit.cell.length());
		}
	}
}
