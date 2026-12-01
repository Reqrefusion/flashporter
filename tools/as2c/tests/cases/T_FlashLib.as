package
{
	import flash.display.BitmapDataChannel;
	import flash.display.StageAlign;
	import flash.display.StageDisplayState;
	import flash.display.StageScaleMode;
	import flash.events.ErrorEvent;
	import flash.events.Event;
	import flash.events.ProgressEvent;
	import flash.events.SecurityErrorEvent;
	import flash.events.TextEvent;
	import flash.events.TouchEvent;
	import flash.system.Capabilities;
	import flash.system.Security;
	import flash.system.System;
	import flash.text.TextFieldAutoSize;
	import flash.ui.Multitouch;
	import flash.ui.MultitouchInputMode;

	// the small flash.* classes in tools/as2c/lib: constants (values from the Flash documentation),
	// event classes with clone(), the platform answers of Capabilities (StandAlone player).
	public class T_FlashLib
	{
		public static function run():void
		{
			trace(StageAlign.TOP_LEFT, StageScaleMode.NO_SCALE, StageDisplayState.FULL_SCREEN_INTERACTIVE, BitmapDataChannel.ALPHA | BitmapDataChannel.RED, TextFieldAutoSize.LEFT);
			trace(Capabilities.playerType, Capabilities.isDebugger, Capabilities.version.split(" ")[1].split(",")[0]);
			Security.allowDomain("*", "example.com");
			System.gc();
			trace(Security.sandboxType, System.totalMemory >= 0);
			Multitouch.inputMode = MultitouchInputMode.TOUCH_POINT;
			trace(Multitouch.inputMode, Multitouch.supportsTouchEvents);
			var s:SecurityErrorEvent = new SecurityErrorEvent(SecurityErrorEvent.SECURITY_ERROR, false, false, "denied", 2048);
			var c:Event = s.clone();
			trace(c is SecurityErrorEvent, c is ErrorEvent, c is TextEvent, (c as ErrorEvent).errorID, (c as TextEvent).text, c.type);
			var p:ProgressEvent = new ProgressEvent(ProgressEvent.PROGRESS, false, false, 5, 10);
			trace((p.clone() as ProgressEvent).bytesLoaded / (p.clone() as ProgressEvent).bytesTotal);
			var t:TouchEvent = new TouchEvent(TouchEvent.TOUCH_BEGIN);
			trace(t.bubbles, t.touchPointID, isNaN(t.localX), (t.clone() as TouchEvent).type);
		}
	}
}
