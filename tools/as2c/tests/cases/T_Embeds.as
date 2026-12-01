package
{
	// Class values: real classes and [Embed]s (in C an embed is the path of the file), also
	// when they travel through untyped (*) values (Anodyne's Sage: darkness.loadGraphic(Common_Sprites.ending_blend))
	public class T_Embeds
	{
		[Embed(source = "pics/box.png")] public static var BoxPicture:Class;
		[Embed(source = "pics/words.csv", mimeType = "application/octet-stream")] public static var Words:Class;
		public static var files:Object = { words: Words };

		public static function describe(c:*):String
		{
			return String(c);
		}

		public static function run():void
		{
			var k:Class = Animal;
			var a:* = new k();
			trace(a.speak());
			var u:* = Animal;
			var b:* = new u("cat");
			trace(b.speak());
			var e:* = BoxPicture;
			trace(e != null);
			var back:Class = e;
			trace(back == BoxPicture);
			// the file on disk is pics/BOX.png: the tool must use the real letter case (the 3DS sees it)
			trace(String(e));
			// an embedded TEXT file made with `new` from a class known only at run time (Anodyne:
			// minimap.loadMap(new CSV_Data.minimap_csv[name], ...)): a ByteArray whose String() is the text
			var text:String = new T_Embeds.files["words"];
			trace(text);
			trace(new EmbedHolder().pic("Box") != null);
		}
	}
}
