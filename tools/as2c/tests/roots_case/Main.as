package
{
	import flash.display.Sprite;
	import flash.utils.getDefinitionByName;

	public class Main extends Sprite
	{
		public function Main()
		{
			var d:DynBox = new DynBox();
			d.extra = 5;
			trace(d.extra);
			var name:String = "Lev" + "el1";
			var c:Class = getDefinitionByName(name) as Class;
			trace(c != null);
			var k:Class = getDefinitionByName("Named") as Class;
			trace(k != null);
		}
	}
}
