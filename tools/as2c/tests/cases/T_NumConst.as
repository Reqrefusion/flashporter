package
{
	// Numbers the converter writes into C itself (2026-11-22, after Number.MAX_VALUE was written as
	// 1.79769313486231e+308, smaller than the real one):
	//   - the constants of Number, int, uint and Math (Math.E and LN2 ... SQRT2 had no C definition);
	//   - number literals: AS3 has no octal (010 is ten, C read eight; 08 did not compile), hex past
	//     32 bits is a Number;
	//   - Math.max / min with 0 or 1 argument (did not compile), Math.round (floor(x + 0.5) rounded
	//     0.49999999999999994 up), Math.pow(1, NaN) is NaN (C: 1).
	public class T_NumConst
	{
		public static function run():void
		{
			trace(Number.MAX_VALUE == 1.7976931348623157e308, Number.MAX_VALUE * 2 == Infinity, Number.MAX_VALUE / 2 * 2 == Number.MAX_VALUE);
			trace(Number.MIN_VALUE > 0, Number.POSITIVE_INFINITY, Number.NEGATIVE_INFINITY, isNaN(Number.NaN));
			trace(int.MAX_VALUE, int.MIN_VALUE, uint.MAX_VALUE, uint.MIN_VALUE);
			trace(Math.PI == 3.141592653589793, Math.E == Math.exp(1), Math.LN2 == Math.log(2), Math.LN10 == Math.log(10));
			trace(Math.abs(Math.LOG2E * Math.LN2 - 1) < 1e-15, Math.abs(Math.LOG10E * Math.LN10 - 1) < 1e-15);
			trace(Math.SQRT2 == Math.sqrt(2), Math.SQRT1_2 == Math.sqrt(0.5));
			trace(010, 08, 0009, 007.5, 0x10, 0xFFFFFFFF, 0x100000000, 4294967296);
			trace(Math.max(), Math.min(), Math.max(3), Math.min(-2), Math.max(1, 5, 3), Math.min(4, -1, 2));
			trace(isNaN(Math.max(1, NaN)), isNaN(Math.min(NaN, 1)));
			trace(Math.round(0.49999999999999994), Math.round(4503599627370497) == 4503599627370497, Math.round(2.5), Math.round(-2.5), 1 / Math.round(-0.3));
			trace(isNaN(Math.pow(1, NaN)), isNaN(Math.pow(-1, Infinity)), Math.pow(NaN, 0), Math.pow(2, 10));
			var f:Function = Math.round;
			var g:Function = Math.pow;
			trace(f(0.49999999999999994), isNaN(g(1, NaN)));
		}
	}
}
