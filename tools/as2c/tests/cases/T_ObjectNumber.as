package
{
	// 2026-11-27 (emit.py conv, as3rt.c as3_obj_num): a typed object used as a number is its valueOf() (AS3's
	// ToPrimitive, number hint), else its string read as a number. The C code took the object's ADDRESS:
	// `new Date(5) < new Date(6)` depended on where the two were made (T_Date failed in a pool build).
	public class T_ObjectNumber
	{
		private var v:Number;

		public function T_ObjectNumber(v:Number)
		{
			this.v = v;
		}

		public function valueOf():Number
		{
			return v;
		}

		public static function run():void
		{
			var a:T_ObjectNumber = new T_ObjectNumber(42), b:T_ObjectNumber = new T_ObjectNumber(7);
			trace(a < b, b < a, a > 40, Number(a), int(b));
			var d1:Date = new Date(1000), d2:Date = new Date(2000);
			var later:Date = new Date(3000);
			trace(d2 < d1, d1 < d2, later > d2, Number(d1));
			var plain:T_Plain = new T_Plain();
			trace(isNaN(Number(plain)), plain < plain);
		}
	}
}

class T_Plain
{
}
