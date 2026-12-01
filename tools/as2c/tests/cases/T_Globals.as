package
{
	import flash.display.Sprite;
	import flash.display.Stage;
	import flash.events.TimerEvent;
	import flash.ui.Keyboard;
	import flash.utils.Timer;
	import flash.utils.clearInterval;
	import flash.utils.clearTimeout;
	import flash.utils.getTimer;
	import flash.utils.setInterval;
	import flash.utils.setTimeout;

	// Package-level functions written in AS3 (tools/as2c/lib: escape, encodeURIComponent..., and
	// flash.utils.setTimeout / setInterval with flash.utils.Timer, run by Stage.enterFrame), the
	// full name flash.ui.Mouse, flash.ui.Keyboard codes, DisplayObject.mouseX. Expected values: the
	// ECMA-262 / Flash rules.
	public class T_Globals
	{
		public static var log:Array = [];

		public static function run():void
		{
			trace(escape("a b+c/ü€"), unescape("%u20AC%41%zz"));
			trace(encodeURIComponent("a b&c/ü€"), encodeURI("http://x.com/a b?q=ü#f"));
			trace(decodeURIComponent("%C3%BC%20x"), decodeURI("%3B%20"));
			try { decodeURIComponent("%E2%82"); } catch (e:URIError) { trace(e.errorID); }
			var f:Function = escape;
			trace(f("a b"));

			var stage:Stage = new Stage();
			setTimeout(function(a:int, b:String):void { log.push("t" + a + b); }, 10, 1, "x");
			var iv:uint = setInterval(function():void { log.push("i"); if (log.length > 3) clearInterval(iv); }, 1);
			var tm:Timer = new Timer(1, 2);
			tm.addEventListener(TimerEvent.TIMER, function(e:TimerEvent):void { log.push("T" + tm.currentCount); });
			tm.addEventListener(TimerEvent.TIMER_COMPLETE, function(e:TimerEvent):void { log.push("C"); });
			tm.start();
			clearTimeout(setTimeout(function():void { log.push("never"); }, 1));
			for (var frame:int = 0; frame < 5; frame++) {
				var t0:int = getTimer();
				while (getTimer() < t0 + 12) {}
				stage.enterFrame();
			}
			trace(log, tm.running, tm.currentCount);
			try { new Timer(-1); } catch (e2:RangeError) { trace(e2.errorID); }

			flash.ui.Mouse.hide();
			trace(flash.ui.Mouse.hidden, Keyboard.SPACE, Keyboard.A, Keyboard.F1, Keyboard.NUMPAD_0);
			var s:Sprite = new Sprite();
			s.x = 10;
			s.scaleY = 2;
			stage.addChild(s);
			flash.display.DisplayObject.pointerX = 50;
			flash.display.DisplayObject.pointerY = 30;
			trace(s.mouseX, s.mouseY, stage.mouseX);
		}
	}
}
