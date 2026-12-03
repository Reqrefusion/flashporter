package
{
	// one place of the program that reads a member and calls a method by name on objects of many classes in
	// turn (a Flixel 1 state's children): as3rt.c siteWays, dyn_bool_site. Every class keeps `on` in its own way:
	// a Boolean, an int, a String, a getter, an untyped var, a dynamic property, a plain Object, a static one.
	public class T_SiteClasses
	{
		public static function run():void
		{
			var all:Array = [new SC_Bool(true), new SC_Bool(false), new SC_Sub(true), new SC_Int(0), new SC_Int(3),
				new SC_Str(""), new SC_Str("no"), new SC_Get(true), new SC_Get(false), new SC_Any(null), new SC_Any(new Object()),
				new SC_Dyn(), {on: true, name: function():String { return "plain"; }}, {on: 0, name: function():String { return "plain0"; }}];
			var dyn:* = new SC_Dyn();
			dyn.on = 1;
			all.push(dyn);
			var i:int, round:int;
			for (round = 0; round < 3; round++)
			{
				var line:String = "";
				for (i = 0; i < all.length; i++)
				{
					if (all[i] != null && all[i].on)
						line += all[i].name() + " ";
					else
						line += "- ";
				}
				trace(line);
				// the same objects in another order: each place has seen the classes before
				all.reverse();
			}
			// the value itself, not as a Boolean
			line = "";
			for (i = 0; i < all.length; i++)
				line += String(all[i].on is Object && !(all[i].on is Number) && !(all[i].on is String) && !(all[i].on is Boolean) ? "object" : all[i].on) + ",";
			trace(line);
			// a change is seen at once
			(all[14] as SC_Bool).on = false;
			line = "";
			for (i = 0; i < all.length; i++)
				line += all[i].on ? "1" : "0";
			trace(line);
			// text with brackets and quotes inside the read's operands
			var bag:Object = {"a)(\"": new SC_Bool(true)};
			trace(bag["a)(\""].on ? "yes" : "no", !bag["a)(\""].on);
		}
	}
}

class SC_Bool
{
	public var pad:Number = 1;
	public var on:Boolean;
	public function SC_Bool(v:Boolean) { on = v; }
	public function name():String { return "bool"; }
}

class SC_Sub extends SC_Bool
{
	public function SC_Sub(v:Boolean) { super(v); }
	override public function name():String { return "sub"; }
}

class SC_Int
{
	public var on:int;
	public function SC_Int(v:int) { on = v; }
	public function name():String { return "int" + on; }
}

class SC_Str
{
	public var on:String;
	public function SC_Str(v:String) { on = v; }
	public function name():String { return "str"; }
}

class SC_Get
{
	private var v:Boolean;
	public function SC_Get(v:Boolean) { this.v = v; }
	public function get on():Boolean { return v; }
	public function name():String { return "get"; }
}

class SC_Any
{
	public var on:*;
	public function SC_Any(v:*) { on = v; }
	public function name():String { return "any"; }
}

dynamic class SC_Dyn
{
	public function name():String { return "dyn"; }
}
