package
{
	import org.flixel.*;

	public class DocState extends FlxState
	{
		override public function create():void
		{
			trace("never created in this test");
		}
	}
}
