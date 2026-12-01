package
{
	// Code scan 2026-11-27, second batch.
	// KS-19: a switch on an int with case 5.5 (C2052), case 4294967295 (matched -1) or a repeated case.
	// KS-23: this.foo() in a class whose base has a static foo: the instance method is called.
	// KS-24: the class body's statements run in order with the static initialisers.
	public class T_ScanLang2 extends ScanBaseS
	{
		public static var a:int = 1;
		{
			a = 5;
		}
		public static var b:int = a;

		public function foo():String
		{
			return "instance";
		}

		public function callFoo():String
		{
			return this.foo() + " " + foo();
		}

		private static function pick(i:int):String
		{
			switch (i) {
			case 5.5:
				return "half";
			case 4294967295:
				return "big";
			case 2:
				return "two";
			case 2:
				return "two again";
			default:
				return "other";
			}
		}

		public static function run():void
		{
			trace(pick(-1), pick(2), pick(5));
			var u:uint = 4294967295;
			switch (u) {
			case 4294967295:
				trace("max");
				break;
			case -1:
				trace("minus one");
				break;
			}
			trace(new T_ScanLang2().callFoo());
			trace(a, b);
		}
	}
}
