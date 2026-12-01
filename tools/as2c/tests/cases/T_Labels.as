package {
	// Labelled break/continue: the translator must jump to the named loop, not
	// to the nearest C loop. Before 2026-11-16 it emitted a plain break/continue.
	public class T_Labels {
		public static function run():void {
			var out:String = "";
			outer: for (var i:int = 0; i < 3; i++) {
				for (var j:int = 0; j < 3; j++) {
					if (j == 1) continue outer;
					out += (out == "" ? "" : " ") + i + "" + j;
				}
			}
			trace(out);

			var n:int = 0;
			outer2: while (n < 5) {
				n++;
				if (n == 3) break outer2;
			}
			trace(n);

			var m:int = 0;
			outer3: do {
				m++;
				if (m == 2) continue outer3;
				if (m == 4) break outer3;
			} while (m < 5);
			trace(m);
		}
	}
}
