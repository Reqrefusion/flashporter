package
{
	import flash.utils.Dictionary;

	// A Dictionary keyed by objects: for (k in dict) gives the objects back (gskinner GTween's tickList).
	// The order of the keys is not fixed in Flash; here it is the order they were added.
	public class T_DictKeys
	{
		public var tag:String;

		public function T_DictKeys(tag:String = "")
		{
			this.tag = tag;
		}

		public static function run():void
		{
			var d:Dictionary = new Dictionary(true);
			var a:T_DictKeys = new T_DictKeys("A");
			var b:T_DictKeys = new T_DictKeys("B");
			d[a] = 1;
			d["s"] = 2;
			d[b] = 3;
			var out:String = "";
			for (var k:Object in d)
				out += (k is T_DictKeys ? T_DictKeys(k).tag : String(k)) + "=" + d[k] + " ";
			trace(out);
			delete d[a];
			var n:int = 0;
			for (var k2:Object in d)
				n++;
			trace(n, d[b], d[a]);
		}
	}
}
