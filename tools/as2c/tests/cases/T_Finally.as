package
{
	// try / finally with a jump out of the try or catch body (2026-11-22): `return`, `break` and
	// `continue` out of a try left it without running the finally block (the generated C returned
	// at once). AS3 runs the finally block on every way out: normal end, return, break, continue,
	// labelled break / continue, an error caught or not, an error thrown in the catch body.
	public class T_Finally
	{
		private static var log:String = "";

		private static function retTry():int
		{
			try {
				log += "t";
				return 1;
			} finally {
				log += "f";
			}
			return 0;
		}

		private static function retCatch():int
		{
			try {
				throw new Error("x");
			} catch (e:Error) {
				log += "c";
				return 2;
			} finally {
				log += "f";
			}
			return 0;
		}

		// the value is taken before the finally block runs
		private static function retValueFirst():int
		{
			var v:int = 3;
			try {
				return v;
			} finally {
				v = 99;
				log += "v" + v;
			}
			return 0;
		}

		// a return in the finally block wins
		private static function retOverride():String
		{
			try {
				return "try";
			} finally {
				return "finally";
			}
			return "end";
		}

		// two finally blocks, innermost first
		private static function retNested():int
		{
			try {
				try {
					return 4;
				} finally {
					log += "1";
				}
			} finally {
				log += "2";
			}
			return 0;
		}

		private static function retVoid():void
		{
			try {
				log += "a";
				return;
			} finally {
				log += "b";
			}
			log += "never";
		}

		// an error thrown in the catch body: the finally block runs, then the error goes on
		private static function throwInCatch():void
		{
			try {
				throw new Error("one");
			} catch (e:Error) {
				throw new Error("two");
			} finally {
				log += "F";
			}
		}

		// no catch: the finally block runs, the error goes on out
		private static function throwNoCatch():void
		{
			try {
				throw new Error("three");
			} finally {
				log += "G";
			}
		}

		// a finally block that throws in the middle of a return
		private static function finallyThrows():int
		{
			try {
				return 7;
			} finally {
				throw new Error("from finally");
			}
			return 0;
		}

		public static function run():void
		{
			trace(retTry(), log);
			log = "";
			trace(retCatch(), log);
			log = "";
			trace(retValueFirst(), log);
			log = "";
			trace(retOverride());
			trace(retNested(), log);
			log = "";
			retVoid();
			trace(log);
			log = "";
			try {
				throwInCatch();
			} catch (e:Error) {
				trace("out", e.message, log);
			}
			log = "";
			try {
				throwNoCatch();
			} catch (e2:Error) {
				trace("out", e2.message, log);
			}
			try {
				trace(finallyThrows());
			} catch (e3:Error) {
				trace("out", e3.message);
			}

			// break / continue out of a try with finally
			log = "";
			for (var i:int = 0; i < 4; i++) {
				try {
					if (i == 1)
						continue;
					if (i == 3)
						break;
					log += "b" + i;
				} finally {
					log += "f" + i;
				}
			}
			trace(log, i);

			// break / continue out of a catch body
			log = "";
			for (var j:int = 0; j < 3; j++) {
				try {
					throw new Error("e" + j);
				} catch (e4:Error) {
					if (j == 0)
						continue;
					log += e4.message;
					break;
				} finally {
					log += "F" + j;
				}
			}
			trace(log, j);

			// labelled break and continue across two trys
			log = "";
			outer: for (var a:int = 0; a < 3; a++) {
				try {
					for (var b:int = 0; b < 3; b++) {
						try {
							if (b == 1)
								continue outer;
							if (a == 2)
								break outer;
							log += "[" + a + b + "]";
						} finally {
							log += "i";
						}
					}
				} finally {
					log += "o";
				}
			}
			trace(log, a);

			// a break inside a loop inside the try does not leave the try
			log = "";
			try {
				for (var k:int = 0; k < 5; k++) {
					if (k == 2)
						break;
					log += k;
				}
				log += "x";
			} finally {
				log += "f";
			}
			trace(log);

			// a switch break inside a try with finally inside the switch
			log = "";
			for (var m:int = 0; m < 2; m++) {
				switch (m) {
					case 0:
						try {
							log += "s0";
							break;
						} finally {
							log += "F";
						}
					case 1:
						log += "s1";
						break;
				}
			}
			trace(log);

			// the try handler is gone after the jumps: an error now goes to this catch
			try {
				throw new Error("last");
			} catch (e5:Error) {
				trace("caught", e5.message);
			}
		}
	}
}
