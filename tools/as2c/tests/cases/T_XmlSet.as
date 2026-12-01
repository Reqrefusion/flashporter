package
{
	// E4X assignment to a child: xml.name = value replaces the children of that name (Snailiad's save:
	// PlayState.saveData.xml.vars = list). A string makes one element with that text; an XML puts that
	// element in their place; a new name is added at the end.
	public class T_XmlSet
	{
		public static function run():void
		{
			var x:XML = new XML("<r><a>1</a><b>k</b><a>2</a></r>");
			x.a = "z";
			trace(x.a, x.children().length(), x.children()[0].name(), x.children()[1].name());
			x.c = "new";
			trace(x.c, x.children().length(), x.children()[2].name());
			x.b = new XML("<b>other</b>");
			trace(x.b, x.children().length());
		}
	}
}
