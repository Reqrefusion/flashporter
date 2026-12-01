// The value of an assignment used inside an expression is the value BEFORE the target's int/uint
// coercion (ASC: dup, then convert_u / convert_i, then setlocal). Fear Less!'s Gen.Determine:
// `if (0 >= (_loc7_ = _loc7_ - p))` on a uint picks an obstacle; with the coerced value it wrapped
// to 4 billion, the test was never true and every obstacle was the fallback skull.
public class T_AssignValue
{
	public static function run():void
	{
		var u:uint = 5;
		var r:Boolean = 0 >= (u = u - 7);
		trace(r, u);
		var i:int = 0;
		var x:Number = (i = 3.7);
		trace(x, i);
		var a:uint = 1;
		var o:Object = {};
		o.p = a = 2.5;
		trace(o.p, a);
		u = u - 10; // a statement: only the target matters
		trace(u);
		var left:uint = 10;
		var picks:Array = [4, 4, 4];
		var k:int = 0;
		while (k < picks.length) {
			if (0 >= (left = left - picks[k]))
				break;
			k++;
		}
		trace(k, left);
	}
}
