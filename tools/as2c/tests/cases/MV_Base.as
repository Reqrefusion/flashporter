package
{
	import flash.events.Event;
	import flash.events.EventDispatcher;

	// T_MethodValue: a base class that registers its own method as a listener (Flixel's FlxGame:
	// addEventListener(Event.ENTER_FRAME, create)); a subclass overrides that method. (Not named create
	// here: in the native-Flixel test build that name is one of the engine's own virtual slots.)
	public class MV_Base extends EventDispatcher
	{
		public var log:Array = [];

		public function MV_Base()
		{
			super();
			addEventListener("go", onGo);
		}

		protected function onGo(e:Event):void
		{
			log.push("base");
			removeEventListener("go", onGo);
		}

		public function hello():String
		{
			return "base hello";
		}

		public function helloValue():Function
		{
			return hello;
		}
	}
}
