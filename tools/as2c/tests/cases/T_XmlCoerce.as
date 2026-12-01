package
{
	// a value of type * given where XML is wanted (Anodyne: patch_some_tree(RAW_STATEFUL, load.data.stateful)):
	// an XML object as it is, a String parsed. And an XML literal with nested and self-closing elements
	// (`</` after `>` was read as the start of a regular expression).
	public class T_XmlCoerce
	{
		private static function names(x:XML):String
		{
			return x == null ? "null" : x.map.@name + " " + x.map.grid.@x;
		}

		public static function run():void
		{
			var data:Object = {xml: <root><map name="BEDROOM"><grid x="1"/></map></root>,
			                   text: "<root><map name=\"STREET\"><grid x=\"2\"/></map></root>"};
			trace(names(data.xml));
			trace(names(data.text));
			trace(names(data.missing));
		}
	}
}
