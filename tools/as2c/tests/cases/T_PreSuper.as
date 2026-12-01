package
{
	import flash.display.Sprite;

	// A Flash Player class is complete as soon as the object exists: a subclass may use it before it
	// calls super() (Snailiad's Preloader: addChild(bg) first). The library's AS3 classes stand for
	// them, so their fields are set when the object is made (X_fields), not in their constructor.
	public class T_PreSuper extends Sprite
	{
		public var mine:int = 7;

		public function T_PreSuper()
		{
			addChild(new Sprite());
			trace("before super", numChildren, mine);
			super();
			trace("after super", numChildren);
		}

		public static function run():void
		{
			var p:T_PreSuper = new T_PreSuper();
			p.addChild(new Sprite());
			trace(p.numChildren);
		}
	}
}
