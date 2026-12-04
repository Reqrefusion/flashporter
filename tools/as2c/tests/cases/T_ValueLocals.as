package
{
	import flash.utils.ByteArray;

	// untyped locals that get the type their values show (emit.py type_value_locals), and those that must not
	public class T_ValueLocals
	{
		private var wave:ByteArray = new ByteArray();
		private var rows:Array = [1, 2, 3];
		private var cnt:int = 0;
		private var level:Number = 2.5;

		private static function kind(v:*):String
		{
			return v === undefined ? "undefined" : typeof v;
		}

		// the MOD player's loop: a sum, the decompiler's copies of the operand stack
		private function samples():void
		{
			var sum:* = 0;
			var at:int = 0;
			var i:int = 0;
			while (i < 4)
			{
				sum = 0;
				sum += int(rows[i % 3]) * 200;
				if (sum > 500)
				{
					sum = 500;
				}
				var _temp_1:* = wave;
				cnt = (at = cnt) + 1;
				_temp_1[at] = sum & 0xFF;
				var _temp_2:* = wave;
				cnt = (at = cnt) + 1;
				_temp_2[at] = sum >> 8;
				var _temp_3:* = rows;
				_temp_3[i % 3] += sum / 8;
				i++;
			}
			trace(wave.length, wave[0], wave[1], wave[4], wave[5], rows, sum, sum is int, typeof sum);
		}

		// numbers of every kind; `+` of two numbers only
		private function numbers():void
		{
			var big:* = 2147483647;
			big++;
			var half:* = 7;
			half = half / 2;
			var mix:* = level + cnt;
			mix += Math.floor(half) + half;
			for (var i:* = 0; i < 3; i++)
			{
				mix -= i;
			}
			var pick:* = cnt > 3 ? big : -half;
			trace(big, half, mix, i, pick, -pick, "" + big + half);
			var text:* = 5;
			text += "x"; // a text from here on
			var later:* = 1;
			later = rows[0] > 0 ? "yes" : 2;
			var from:* = 1;
			from = rows; // not a number
			trace(text, later, from, from.length);
		}

		// read before it has a value: undefined, not NaN
		private function early(again:Boolean):void
		{
			trace(kind(a), kind(b), kind(c));
			var a:* = 1;
			if (again)
			{
				var b:* = 2;
			}
			for (var k:int = 0; k < 2; k++)
			{
				trace(k, kind(b), kind(c));
				if (k == 0)
				{
					var c:* = 3;
				}
			}
			if (again) var d:* = 4;
			trace(a, kind(d));
			switch (k)
			{
				case 1:
					var e:* = 5;
				case 2:
					trace(kind(e));
			}
		}

		private function others():void
		{
			var f:* = 1;
			var change:Function = function():void
			{
				f = "from inside";
			};
			change();
			var s:* = "text";
			var o:* = {"a": 1};
			var copy:* = o;
			copy["b"] = 2;
			var list:* = rows;
			list.push(9); // a member: untyped as before
			var none:* = null;
			try
			{
				var gone:* = none as ByteArray;
				gone[0] = 1;
			}
			catch (x:Error)
			{
				trace("null", x.errorID);
			}
			for (var key:* in o)
			{
				key += "!";
				s += key.length;
			}
			trace(f, s, o.b, rows.length);
		}

		public static function run():void
		{
			var t:T_ValueLocals = new T_ValueLocals();
			t.samples();
			t.numbers();
			t.early(false);
			t.early(true);
			t.others();
		}
	}
}
