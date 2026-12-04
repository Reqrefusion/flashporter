package
{
	// a tile map's CSV: the pieces of split(",") that are only read as numbers are read as numbers at once
	// (emit.py split_numbers, push_numbers). Each text is also read the long way
	public class T_MapNumbers
	{
		public var _data:Array;
		public var widthInTiles:uint;
		public var heightInTiles:uint;

		// Flixel 2.55 FlxTilemap.loadMap
		private function load(map:String):void
		{
			var columns:Array;
			var rows:Array = map.split("\n");
			heightInTiles = rows.length;
			widthInTiles = 0;
			_data = new Array();
			var row:uint = 0;
			var column:uint;
			while (row < heightInTiles)
			{
				columns = rows[row++].split(",");
				if (columns.length <= 1)
				{
					heightInTiles = heightInTiles - 1;
					continue;
				}
				if (widthInTiles == 0)
					widthInTiles = columns.length;
				column = 0;
				while (column < widthInTiles)
					_data.push(uint(columns[column++]));
			}
		}

		// the same with a variable the translator leaves alone; the step as a statement (Flixel 1.x)
		private static function slow(map:String):Array
		{
			var out:Array = [], width:uint = 0;
			for each (var line:String in map.split("\n"))
			{
				var pieces:* = line.split(",");
				if (pieces.length <= 1)
					continue;
				if (width == 0)
					width = pieces.length;
				for (var i:uint = 0; i < width; i++)
					out.push(uint(pieces[i]));
			}
			return out;
		}

		private function step(line:String, data:Array, width:uint):void
		{
			var a:Array = line.split(",");
			var i:uint = 0;
			while (i < width)
			{
				data.push(uint(a[i]));
				i++;
			}
		}

		private static function numbers(line:String):String
		{
			var a:Array = null;
			a = line.split(",");
			var s:String = a.length + ":";
			for (var i:int = 0; i < a.length; i++)
				s += " " + Number(a[i]) + "/" + int(a[i]);
			return s;
		}

		private static function kept(line:String):String
		{
			var a:Array = line.split(",");
			var b:Array = line.split(",");
			b.length = 2;
			return a.join("+") + " " + typeof a[0] + " " + int(b[1]);
		}

		public static function run():void
		{
			var t:T_MapNumbers = new T_MapNumbers();
			for each (var map:String in ["1,2,3\n4,5,6\n7,8,9\n", "1,2,3\r\n4,5,6\r\n\r\n", "0,70000,-1\n007, 8 ,9.75\n1e2,0x1F,abc\n,,\n",
					"1,2,3,4\n5,6\n7,8,9,10,11\n", "", "5", "32767,32768\n-32767,-32768\n-0,-\n"])
			{
				t.load(map);
				trace(t.widthInTiles, t.heightInTiles, t._data, t._data.toString() == slow(map).toString());
			}
			trace(numbers("1,2,32767,99999"), numbers("-5,-0,,\r,3\r"), numbers("1.5,x,-,+4"), numbers(""));
			trace(kept("01,2,3"));
			var d:Array = [];
			t.step("1,2,3", d, 5);
			t.step("4,-5,6", d, 3);
			d.push("text");
			t.step("7,8", d, 2);
			trace(d);
			try
			{
				t.load(null);
			}
			catch (e:Error)
			{
				trace("null", e.errorID);
			}
			// a wide map
			var line:String = "";
			for (var i:int = 0; i < 3000; i++)
				line += (i % 700) + (i < 2999 ? "," : "\n");
			t.load(line + line);
			trace(t.widthInTiles, t.heightInTiles, t._data.length, t._data[2999], t._data[3001], t._data[5999]);
		}
	}
}
