// Declarations only (tools/as2c/lib_native): a listener whose object is held weakly (as3/as3rt.c
// NativeWeak_*): hold() gives null for anything but a method closure (obj.method).
package
{
	public class NativeWeak
	{
		public static function hold(listener:*):* { return null; }
		public static function get(holder:*):* { return null; }
		public static function same(holder:*, listener:*):Boolean { return false; }
	}
}
