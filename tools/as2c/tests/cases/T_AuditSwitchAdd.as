package
{
	import flash.display.Sprite;
	import flash.display.Stage;
	import flash.events.Event;
	import flash.geom.Rectangle;

	// EKT-09 (2026-11-25): a switch on a String with a case that returns an int: that case never matches
	// (===), but Flash still calls it when the cases before it did not match; the converter dropped the
	// call. EKT-08: an ADDED listener that moves the child off the stage: no ADDED_TO_STAGE for it.
	public class T_AuditSwitchAdd
	{
		private static function numberCase():int
		{
			trace("numberCase");
			return 1;
		}

		private static function textCase(s:String):String
		{
			trace("textCase " + s);
			return s;
		}

		private static function pick(v:String):String
		{
			switch (v) {
				case textCase("a"):
					return "A";
				case numberCase():
					return "number";
				case textCase("b"):
					return "B";
				default:
					return "none";
			}
		}

		public static function run():void
		{
			trace(pick("a"));
			trace(pick("b"));
			trace(pick("z"));

			var onStage:Sprite = new Sprite();
			var stage:Stage = new Stage(400, 240);
			stage.addChild(onStage);
			var detached:Sprite = new Sprite();
			var child:Sprite = new Sprite();
			child.addEventListener(Event.ADDED, function(e:Event):void {
				if (e.target == child && child.parent == onStage)
					detached.addChild(child);
			});
			child.addEventListener(Event.ADDED_TO_STAGE, function(e:Event):void {
				trace("ADDED_TO_STAGE", child.stage != null);
			});
			onStage.addChild(child);
			trace(child.parent == detached, child.stage == null);

			// EKT-07: the stylus goes to what is drawn: not to the part a scrollRect cuts away, not to a mask
			var touch:Stage = new Stage(400, 240);
			var holder:Sprite = new Sprite();
			holder.scrollRect = new Rectangle(0, 0, 10, 10);
			var inner:DispBox = new DispBox(100, 100);
			holder.addChild(inner);
			touch.addChild(holder);
			trace(touch.mouseTargetAt(5, 5) == inner, touch.mouseTargetAt(50, 50) == inner);
			var masked:DispBox = new DispBox(20, 20);
			masked.x = 200;
			var m:DispBox = new DispBox(100, 100);
			m.x = 200;
			touch.addChild(masked);
			touch.addChild(m);
			masked.mask = m;
			trace(touch.mouseTargetAt(205, 5) == masked, touch.mouseTargetAt(250, 50) == m);

		}
	}
}
