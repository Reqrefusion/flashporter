package
{
	// `while (i < n) { if (list[i].name == key) ... i++; }`: the search is one call (emit.py name_search, as3rt.c
	// List_seek_site); what it may not pass over: other classes, plain objects, null names, a missing item
	public class T_NameSearch
	{
		private var _items:Array = [];

		public static function run():void
		{
			var t:T_NameSearch = new T_NameSearch();
			t._items.push(new NS_Anim("idle"), new NS_Anim("walk"), new NS_Anim(null), new NS_Anim("187"), new NS_Anim("walk"));
			for (var k:int = 0; k < 300; k += 60)
				t._items.push(new NS_Anim(k.toString()));
			trace(t.find("idle"), t.find("walk"), t.find("wal"), t.find("187"), t.find("120"), t.find("1200"), t.find("none"), t.find(""));
			trace(t.find(null), t.find((100 + 87).toString()), t.all("walk"), t.all("60"));
			t._items.splice(1, 0, {name: "walk"}, new NS_Other());
			trace(t.find("walk"), t.find("other"), t.find("240"), t.all("walk"));
			t._items.push({name: 240});
			trace(t.all("240"));
			// past the list's end: the item is undefined, the error is the loop's own
			try { t.findTo("none", 50); trace("no error"); } catch (e:Error) { trace(e.errorID != 0); }
			trace(t.findTo("walk", 50), t.findTo("idle", 0));
		}

		private function find(key:String):int
		{
			var i:uint = 0;
			var n:uint = _items.length;
			while (i < n)
			{
				if (_items[i].name == key)
				{
					return i;
				}
				i++;
			}
			return -1;
		}

		private function findTo(key:String, n:int):int
		{
			var i:int = 0;
			while (i < n)
			{
				if (_items[i].name == key)
				{
					return i;
				}
				i++;
			}
			return -1;
		}

		private function all(key:String):String
		{
			var i:uint = 0, n:uint = _items.length, out:String = "";
			while (i < n)
			{
				if (_items[i].name == key)
				{
					out += i + ".";
				}
				i++;
			}
			return out;
		}
	}
}

class NS_Anim
{
	public var delay:Number = 0;
	public var name:String;
	public function NS_Anim(n:String) { name = n; }
}

class NS_Other
{
	public static var reads:int = 0;
	public function get name():String { reads++; return "other"; }
}
