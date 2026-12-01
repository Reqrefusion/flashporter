package
{
	// int / uint / Number arithmetic and conversions.
	public class T_Numbers
	{
		public static function run():void
		{
			var a:int = 7 / 2;
			trace(a);
			trace(7 / 2);
			trace(int(-3.7), int(3.7));
			var u:uint = uint(-1);
			trace(u);
			trace(-7 % 3);
			trace(5.5 % 2);
			trace(Math.round(-2.5), Math.round(2.5));
			trace(Math.floor(-0.5));
			trace(parseInt("0x1F"), parseInt("12px"), parseFloat("3.5e2"));
			trace(Number("12") + 1);
			trace(isNaN(Number("abc")));
			var x:int = 2147483647;
			x++;
			trace(x);
			trace(1 / 0, -1 / 0);
			trace(0xFF0000 >> 16, 0x80000000 >>> 31, -8 >> 1);
			var big:Number = 1e21;
			trace(big);
			var half:Number;
			trace(half);
			var count:int;
			count += 2;
			trace(count);
			var mixed:Number = 3;
			mixed /= 2;
			trace(mixed);
			var i:int = 10;
			i /= 4;
			trace(i);
		}
	}
}
