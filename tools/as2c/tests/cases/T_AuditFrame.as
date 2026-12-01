package
{
	import flash.display.Sprite;
	import flash.display.Stage;
	import flash.events.Event;

	// The frame's events in Flash Player's order (audit AUD-040): ENTER_FRAME, FRAME_CONSTRUCTED,
	// EXIT_FRAME, and RENDER only in a frame after stage.invalidate(). The library sent only the first
	// and the third.
	public class T_AuditFrame
	{
		public static function run():void
		{
			var stage:Stage = new Stage(400, 240);
			var s:Sprite = new Sprite();
			stage.addChild(s);
			var log:Array = [];
			s.addEventListener(Event.ENTER_FRAME, function(e:Event):void { log.push("enter"); });
			s.addEventListener(Event.FRAME_CONSTRUCTED, function(e:Event):void { log.push("constructed"); });
			s.addEventListener(Event.EXIT_FRAME, function(e:Event):void { log.push("exit"); });
			s.addEventListener(Event.RENDER, function(e:Event):void { log.push("render"); });
			stage.enterFrame();
			trace(log);
			log = [];
			stage.invalidate();
			stage.enterFrame();
			trace(log);
			log = [];
			stage.enterFrame();
			trace(log);
		}
	}
}
