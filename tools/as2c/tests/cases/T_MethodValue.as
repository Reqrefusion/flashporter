package
{
	import flash.events.Event;

	// A method taken as a value (a listener, a callback) is bound to the object: the override of the
	// object's class runs, not the method of the class that wrote the reference. Fear Less! (2026-11-23):
	// FlxGame's addEventListener(ENTER_FRAME, create) called FlxGame.create, never Core.create; Core.MCscore
	// stayed null and the buttons of the results screen (Try again, Upgrades, Back to menu) did nothing.
	// super.method as a value stays the parent's method.
	public class T_MethodValue
	{
		public static function run():void
		{
			var s:MV_Sub = new MV_Sub();
			s.dispatchEvent(new Event("go"));
			s.dispatchEvent(new Event("go"));
			trace(s.log);
			var f:Function = s.helloValue();
			trace(f());
			var b:MV_Base = new MV_Base();
			trace(b.helloValue()());
			trace(s.superValue()());
			var g:Function = s.hello;
			trace(g());
		}
	}
}
