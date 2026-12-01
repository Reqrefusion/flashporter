package
{
	// == converts (a String and a number compare as numbers), === and switch do not (ECMA-262
	// strict equality; AS3 switch uses ===). as3-js gets these from JS itself; ax3 leaves them to
	// Haxe's type checker. null == undefined, null !== undefined.
	public class T_Equality
	{
		public static function run():void
		{
			var s:String = "1.0";
			var n:Number = 1;
			var i:int = 1;
			var b:Boolean = true;
			var e:String = "";
			trace(s == n, s === n, s != n, s !== n);
			trace(e == 0, b == 1, b === 1, "1" == i, "1" === "1");
			var o:* = "7";
			var on:* = 7;
			var u:* = undefined;
			var nl:* = null;
			trace(o == 7, o === 7, on === 7, o === "7", u == nl, u === nl, nl === null, u === undefined);
			var nan:Number = NaN;
			trace(nan == nan, nan === nan);
			var big:uint = 4294967295;
			trace(big == -1, big === -1);
			switch ("7") { case 7: trace("wrong: number case"); break; case "7": trace("string case"); break; }
			switch (o) { case 7: trace("wrong: number case"); break; default: trace("default"); }
			switch (on) { case "7": trace("wrong: string case"); break; case 7: trace("number case"); break; }
			switch (big) { case -1: trace("wrong: -1"); break; case 4294967295: trace("max"); break; }
		}
	}
}
