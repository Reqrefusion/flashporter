package flash.events
{
	// one listener of an EventDispatcher (not a Flash class). A weak one keeps its method's object weakly
	// (NativeWeak): `listener` is null and `weak` holds it; once the object is collected fn() is null.
	public class ListenerEntry
	{
		public var listener:Function;
		public var weak:*;
		public var useCapture:Boolean;
		public var priority:int;

		public function ListenerEntry(listener:Function, useCapture:Boolean, priority:int, weak:* = null)
		{
			this.listener = weak != null ? null : listener;
			this.weak = weak;
			this.useCapture = useCapture;
			this.priority = priority;
		}

		public function fn():Function
		{
			return weak != null ? NativeWeak.get(weak) : listener;
		}

		public function matches(f:Function):Boolean
		{
			return weak != null ? NativeWeak.same(weak, f) : listener == f;
		}
	}
}
