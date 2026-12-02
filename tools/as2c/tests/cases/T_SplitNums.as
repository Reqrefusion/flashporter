package {
	// split with a one-byte separator reads short numbers while it looks for the separator (as3rt.c as3_str_split)
	public class T_SplitNums {
		public static function run():void {
			show("1,0,187,4095,4096,12345", ",");
			show("07,00,0,-1,1.5, 2,3 ,x,,9", ",");
			show(",,", ",");
			show("5", ",");
			show("5,", ",");
			show(",5", ",");
			show("10203", "0");
			show("111", "1");
			show("1a2b3a4", "a");
			trace("1,2,3,4".split(",", 2).join("|"), "1,2,3,4".split(",", 4).join("|"), "1,2".split(",", 0).length);
			var data:Array = [];
			var row:Array = "3,70000,-5,7,x,32767,32768".split(",");
			for (var i:int = 0; i < row.length; i++)
				data.push(uint(row[i]));
			trace(data.join(" "), data.length);
			data = [];
			for (i = 0; i < 4; i++)
				data.push(Number(row[i]));
			data.push(1.5, null, undefined, "s", true);
			trace(data.join(" "), data.length, data[2] + 1);
			var v:Vector.<int> = new Vector.<int>();
			v.push(1, 2);
			v.push(3);
			trace(v.join(" "), v.length);
		}
		private static function show(s:String, sep:String):void {
			var a:Array = s.split(sep);
			trace(a.length, a.join("|"), Number(a[0]), a[a.length - 1] === "5", typeof a[0]);
		}
	}
}
