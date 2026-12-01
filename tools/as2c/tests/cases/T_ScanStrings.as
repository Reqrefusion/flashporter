package
{
	import flash.utils.getDefinitionByName;

	// Code scan 2026-11-27: runtime cases of String, Array, Number and XMLList that differed from Flash.
	public class T_ScanStrings
	{
		public static function run():void
		{
			// KS-28: an Array is dynamic
			var a:Array = [];
			a.foo = 3;
			trace(a.foo, a.length);

			// KS-30: built-in classes by name
			trace(getDefinitionByName("Object") == Object, getDefinitionByName("String"), getDefinitionByName("Array"));

			// KS-31: split("") by characters, not bytes
			var parts:Array = "äb".split("");
			trace(parts.length, parts[0] == "ä");

			// KS-32: a null separator is "null"; a limit of -1 is uint(-1)
			trace("anullb".split(null).length, "a,b,c".split(",", -1).length);

			// KS-33: concat(undefined) adds the item
			trace([1, 2].concat(undefined).length);

			// KS-34: replace of an empty String
			trace("abc".replace("", "-"));

			// KS-35: an XMLList of two elements as a String is its XML text
			var x:XML = <a><b>1</b><b>2</b></a>;
			trace(String(x.b).indexOf("<b>1</b>"), String(x.b).indexOf("<b>2</b>") > 0);

			// KS-38: indexOf("") from past the end is the length
			trace("abc".indexOf("", 10), "abc".indexOf("", 1));

			// KS-39: only "Infinity" is infinite
			trace(Number("inf"), Number("INF"), Number("infinity"), Number("Infinity"), Number("-Infinity"));

			// KS-40: toFixed of 1e21 and more is toString
			trace((1e21).toFixed(2), (12.5).toFixed(1));
		}
	}
}
