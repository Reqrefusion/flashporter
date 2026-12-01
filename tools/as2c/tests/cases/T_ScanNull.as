package
{
	// Code scan 2026-11-27 KS-02 / KS-14: a method or the length of a null Array (or Vector) is TypeError
	// #1009 in Flash, caught like any error. The translated code read l->length through NULL: the game
	// crashed instead.
	public class T_ScanNull
	{
		private var arr:Array;

		private static function check(label:String, f:Function):void
		{
			try {
				f();
				trace(label + " no error");
			} catch (e:TypeError) {
				trace(label + " " + e.errorID);
			}
		}

		public static function run():void
		{
			var a:Array = null;
			var v:Vector.<int> = null;
			var h:T_ScanNull = new T_ScanNull();
			check("push", function():void { a.push(1); });
			check("push2", function():void { a.push(1, 2); });
			check("unshift", function():void { a.unshift(1); });
			check("pop", function():void { a.pop(); });
			check("shift", function():void { a.shift(); });
			check("reverse", function():void { a.reverse(); });
			check("splice", function():void { a.splice(0, 1); });
			check("slice", function():void { a.slice(); });
			check("join", function():void { a.join(); });
			check("indexOf", function():void { a.indexOf(1); });
			check("concat", function():void { a.concat([1]); });
			check("sort", function():void { a.sort(); });
			check("length", function():void { trace(a.length); });
			check("field length", function():void { trace(h.arr.length); });
			check("vector push", function():void { v.push(1); });
			check("vector length", function():void { trace(v.length); });
			h.arr = [5];
			check("not null", function():void { h.arr.push(6); });
			trace(h.arr.length);
		}
	}
}
