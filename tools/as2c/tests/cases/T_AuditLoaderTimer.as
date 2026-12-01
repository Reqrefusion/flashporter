package
{
	import flash.display.Loader;
	import flash.display.Sprite;
	import flash.display.Stage;
	import flash.events.Event;
	import flash.events.TimerEvent;
	import flash.net.URLRequest;
	import flash.utils.Timer;
	import flash.utils.getTimer;

	// The long-session audit (AS2C_3DS_UZUN_OTURUM_AUDIT_2026-11-25.md): OT-02 a load that was closed, or
	// followed by another load, does not complete; OT-03 the content's loaderInfo is the Loader's and
	// unload() lets the content go; OT-04 a TIMER listener that raises repeatCount gets another tick.
	public class T_AuditLoaderTimer
	{
		public static function run():void
		{
			var stage:Stage = new Stage();
			var log:Array = [];

			var twice:Loader = new Loader();
			twice.contentLoaderInfo.addEventListener(Event.COMPLETE, function(e:Event):void { log.push("twice " + twice.contentLoaderInfo.url); });
			twice.load(new URLRequest("first.swf"));
			twice.load(new URLRequest("second.swf"));
			var closed:Loader = new Loader();
			closed.contentLoaderInfo.addEventListener(Event.COMPLETE, function(e:Event):void { log.push("closed"); });
			closed.load(new URLRequest("third.swf"));
			closed.close();
			var dropped:Loader = new Loader();
			dropped.contentLoaderInfo.addEventListener(Event.COMPLETE, function(e:Event):void { log.push("dropped"); });
			dropped.load(new URLRequest("fourth.swf"));
			dropped.unload();

			var tm:Timer = new Timer(1, 1);
			tm.addEventListener(TimerEvent.TIMER, function(e:TimerEvent):void {
				log.push("T" + tm.currentCount + (tm.running ? "r" : "s"));
				if (tm.currentCount == 1)
					tm.repeatCount = 2;
			});
			tm.addEventListener(TimerEvent.TIMER_COMPLETE, function(e:TimerEvent):void { log.push("C"); });
			tm.start();

			// DS-05: a listener of the load's own events that unloads it, or starts another load: the rest of
			// the first load's events are not sent
			var out:Loader = new Loader();
			out.contentLoaderInfo.addEventListener(Event.OPEN, function(e:Event):void { log.push("open"); out.unload(); });
			out.contentLoaderInfo.addEventListener(Event.INIT, function(e:Event):void { log.push("init-after-unload"); });
			out.contentLoaderInfo.addEventListener(Event.COMPLETE, function(e:Event):void { log.push("complete-after-unload"); });
			out.load(new URLRequest("fifth.swf"));
			var swap:Loader = new Loader();
			var swapped:Boolean = false;
			swap.contentLoaderInfo.addEventListener(Event.OPEN, function(e:Event):void {
				if (!swapped) {
					swapped = true;
					swap.load(new URLRequest("seventh.swf"));
				}
			});
			swap.contentLoaderInfo.addEventListener(Event.COMPLETE, function(e:Event):void { log.push("swap " + swap.contentLoaderInfo.url); });
			swap.load(new URLRequest("sixth.swf"));

			for (var frame:int = 0; frame < 5; frame++) {
				var t0:int = getTimer();
				while (getTimer() < t0 + 12) {}
				stage.enterFrame();
			}
			trace(log.join(","), tm.running, tm.currentCount);
			trace(twice.content != null, twice.content.loaderInfo == twice.contentLoaderInfo, twice.numChildren);
			twice.unload();
			trace(twice.content == null, twice.contentLoaderInfo.content == null, twice.numChildren);

			// OT-09: the console's HOME menu / sleep reach the focus listeners (Stage.setActive)
			var focus:Array = [];
			var s:Sprite = new Sprite();
			s.addEventListener(Event.DEACTIVATE, function(e:Event):void { focus.push("off"); });
			s.addEventListener(Event.ACTIVATE, function(e:Event):void { focus.push("on"); });
			stage.setActive(false);
			stage.setActive(true);
			trace(focus.join(","));
		}
	}
}
