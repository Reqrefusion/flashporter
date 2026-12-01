// Declarations only (tools/as2c/lib_native): reflection for the AS3 library (as3/as3rt.c NativeReflect_*).
// publicVars: the names of the public instance variables of an object's class and its parents (parents
// first), an Array; empty for a plain Object. for...in does not list them; Flash's AMF (SharedObject)
// stores them.
package
{
	public class NativeReflect
	{
		public static function publicVars(object:*):* { return null; }
	}
}
