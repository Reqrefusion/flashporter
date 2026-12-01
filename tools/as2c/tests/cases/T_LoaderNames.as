package
{
	import flash.display.Loader;

	// Loader.isPicture: which load(URLRequest) becomes a Bitmap (2026-11-22). The suffix test
	// `lastIndexOf(".png") == length - 4` was true for a 3-letter name with no extension (-1 == -1),
	// and `.jpeg` for a 4-letter one: such a file was opened as a picture.
	public class T_LoaderNames
	{
		public static function run():void
		{
			var names:Array = ["abc", "swf", "data", "a.b", "png", ".png", "x.png", "X.PNG", "pic.jpg", "pic.jpeg",
				"anim.gif", "level.swf", "map.png?v=2", "noext", "", "jpeg", "a.png.txt", "dir/pic.png"];
			var r:String = "";
			for each (var n:String in names)
				r += n + "=" + (Loader.isPicture(n) ? "1" : "0") + " ";
			trace(r);
			trace(Loader.isPicture(null));
		}
	}
}
