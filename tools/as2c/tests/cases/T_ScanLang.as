package
{
	// Code scan 2026-11-27: translator cases that gave C that does not compile or the wrong value.
	public class T_ScanLang
	{
		private static var calls:int = 0;
		private static var list:Array = [];

		private static function nothing():void
		{
		}

		private static function getList():Array
		{
			calls++;
			return list;
		}

		private static function fromCatch():Function
		{
			try {
				throw new Error("m");
			} catch (e:Error) {
				return function():String { return e.message; };
			}
			return null;
		}

		public static function run():void
		{
			// KS-05: a push of several items is one call: inside a condition only when it is taken, the
			// receiver evaluated once
			var c:Boolean = false;
			var a:Array = [];
			var n:uint = c ? a.push(3, 4) : 0;
			trace(a.length, n);
			c = true;
			n = c ? a.push(3, 4) : 0;
			trace(a.length, n);
			getList().push(1, 2);
			trace(calls, list.length);
			n = a.unshift(1, 2);
			trace(n, a.join(","));

			// KS-06: an interface method as a value
			var x:IScanRun = new ScanRunA();
			var f:Function = x.go;
			trace(f());

			// KS-07: built-in classes as values
			var k:Class = String;
			trace(k);
			trace(Object);
			var o:Object = Array;
			trace(o);
			trace(XML, int);
			trace("k=" + T_ScanLang);

			// KS-12: Number += String
			var num:Number = 1;
			num += "2";
			trace(num);

			// KS-13: split() without a separator
			var s:String = "a b";
			trace(s.split().length, s.split()[0]);

			// KS-15: String += a value that is not a String
			var t:String = null;
			t += true;
			trace(t);
			t = null;
			t += "x";
			trace(t);
			t = "a";
			t += true;
			trace(t);

			// KS-16: null in a conditional with a number
			var oc:* = c ? null : 5;
			trace(oc, oc === null);

			// KS-17: a Number compared with null
			var zero:Number = 0;
			trace(zero == null, zero != null);

			// KS-18: a local named like the translator's temporaries
			var _t1:int = 0;
			var arr:Array = [];
			arr[_t1++] = arr.length > 0 ? arr.pop() : 1;
			trace(_t1, arr[0]);

			// KS-20: the result of a void function used as a value
			var u:* = nothing();
			trace(u);

			// KS-21: the catch variable in a closure
			trace(fromCatch()());

			// KS-26: postfix ++ followed by a division
			var i:int = 6;
			trace(i++ / 2 / 3, i);

			// KS-27: a built-in class's static length
			trace(String.length);
		}
	}
}
