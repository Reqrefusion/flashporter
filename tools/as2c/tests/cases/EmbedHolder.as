package
{
	// Kingdom's PlayState: [Embed] instance fields reached by a name made at run time,
	// this[objType + "Img"] (buildObjects, for level objects that have no class of their own)
	public class EmbedHolder
	{
		[Embed(source = "pics/BOX.png")] private var BoxImg:Class;

		public function pic(name:String):Class
		{
			return this[name + "Img"];
		}
	}
}
