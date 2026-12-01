package
{
	import org.flixel.FlxBasic;
	import org.flixel.FlxGroup;

	// T_Flixel: methods a game adds to FlxGroup (Anodyne has move_to_front), one only ever called by name
	public class TF_Group extends FlxGroup
	{
		public function shuffle_last():void
		{
			members.unshift(members.pop());
		}

		public function move_to_front(o:FlxBasic):void
		{
			members.splice(members.indexOf(o), 1);
			members.push(o);
		}
	}
}
