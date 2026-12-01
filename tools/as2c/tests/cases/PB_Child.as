package
{
	// T_PrivateByName: a class with a private field that the superclass's code tries to reach by name
	public class PB_Child extends PB_Base
	{
		private var parent:* = "kept";
		public var open:int = 3;
		internal var inner:int = 4;

		private function secret():String
		{
			return "s";
		}

		public function check():void
		{
			clearByName(); // PB_Base's this["parent"] = null: not this class's private parent
			trace(parent);
			trace(hasOwnProperty("parent"), hasOwnProperty("open"), hasOwnProperty("inner"), "parent" in this, "open" in this);
			trace(this["parent"], this["secret"]()); // by name from its own class: reached
			var me:* = this;
			trace(me.parent);
			me["parent"] = "set";
			trace(parent);
		}
	}
}
