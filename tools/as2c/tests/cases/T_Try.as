package
{
	import flash.utils.getDefinitionByName;

	// try / catch / finally (Kingdom's PlayState.buildObjects, 2026-11-14):
	//     try { var classRef:Class = getDefinitionByName(objType) as Class; obj = new classRef(x, y); }
	//     catch (error:ReferenceError) { obj = new FlxSprite(x, y, this[objType + "Img"]); }
	// The tool ran the try body and dropped the catch blocks: an object without a class stopped
	// the program instead of taking the catch path.
	public class T_Try
	{
		private static function early():int
		{
			try {
				return 5; // leaves the try: the handler must be removed
			} catch (e:Error) {
				trace("never");
			}
			return 0;
		}

		public static function run():void
		{
			var n:int = 1;
			try {
				trace("a");
				n = 2;
				var c:Class = getDefinitionByName("NoSuchClass") as Class;
				trace("not here");
			} catch (e:ReferenceError) {
				trace("caught", n);
			}
			try {
				var d:Class = getDefinitionByName("Box") as Class;
				trace(d != null);
			} catch (e2:Error) {
				trace("no");
			}
			trace(early());
			try {
				throw new Error("x");
			} catch (e3:Error) {
				trace("caught 2");
			} finally {
				trace("finally");
			}
			try {
				try {
					throw new Error("inner");
				} catch (e4:ReferenceError) {
					trace("wrong");
				}
			} catch (e5:Error) {
				trace("outer");
			}
			for (var i:int = 0; i < 3; i++) {
				try {
					if (i == 1)
						break; // leaves the try too
				} catch (e6:Error) {
				}
			}
			try {
				throw new Error("after break");
			} catch (e7:Error) {
				trace("still caught", i);
			}
		}
	}
}
