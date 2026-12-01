package
{
	// The literal -0 is the Number -0 (1 / -0 is -Infinity). as2c wrote C's (-0), the int 0, so an Array
	// holding -0 gave Infinity (found by T_ShortArray, 2026-11-23). An int cannot hold -0.
	public class T_NegZero
	{
		private static function withDefault(x:Number = -0):Number
		{
			return x;
		}

		public static function run():void
		{
			var a:Number = -0;
			var b:* = -0;
			trace(1 / a, 1 / b);
			trace(1 / -0, 1 / (-0.0), 1 / -(0), 1 / -0x0);
			var arr:Array = [-0, 0];
			trace(1 / arr[0], 1 / arr[1]);
			trace(1 / withDefault(), 1 / withDefault(0));
			var i:int = -0;
			trace(1 / i);
			var o:Object = {z: -0};
			trace(1 / o.z);
		}
	}
}
