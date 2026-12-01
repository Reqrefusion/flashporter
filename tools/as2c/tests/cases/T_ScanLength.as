package
{
	// Code scan 2026-11-27 KS-04: a.length = a.length - 1 on an empty Array is uint 4294967295. The list
	// doubled its capacity until the uint wrapped to 0: an endless loop. ADAPTATION: Flash Player keeps a
	// sparse Array of that length; our Arrays are dense, so a length past the largest Array is RangeError
	// #1005 (as new Array(-1)).
	public class T_ScanLength
	{
		public static function run():void
		{
			var a:Array = [];
			try {
				a.length = a.length - 1;
				trace("length " + a.length);
			} catch (e:RangeError) {
				trace("caught " + e.errorID);
			}
			trace(a.length);
			a.length = 3;
			trace(a.length, a[2]);
		}
	}
}
