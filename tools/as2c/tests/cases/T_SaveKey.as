package
{
	import flash.filesystem.File;
	import flash.net.SharedObject;

	// Save identity (audit F3DS-01, 2026-11-25): getLocal("c", "/a_b") and getLocal("b_c", "/a") are two
	// saves in Flash; the library joined them into one key and one file. A save written under the old
	// file name is still read (and written under the new one), and a write goes to a new file first so a
	// failed one leaves the previous save (audit EKT-01).
	public class T_SaveKey
	{
		private static function clean(name:String):void
		{
			var f:File = new File(name);
			if (f.exists)
				f.deleteFile();
		}

		public static function run():void
		{
			clean(SharedObject.fileName("c", "/a_b"));
			clean(SharedObject.fileName("b_c", "/a"));
			var a:SharedObject = SharedObject.getLocal("c", "/a_b");
			var b:SharedObject = SharedObject.getLocal("b_c", "/a");
			trace(a == b, SharedObject.fileName("c", "/a_b") == SharedObject.fileName("b_c", "/a"));
			a.data.v = 91;
			b.data.v = 5;
			trace(a.flush(), b.flush(), a.data.v, b.data.v);
			trace(SharedObject.fileName("plain"), SharedObject.fileName("x:y") == SharedObject.fileName("x_y"));
			var long:String = "";
			for (var i:int = 0; i < 40; i++)
				long += "abcdefgh";
			trace(SharedObject.fileName(long).length <= 150, SharedObject.fileName(long) == SharedObject.fileName(long + "z"));

			// a save of the old naming: the old key of ("one_x", "/old") was "/old_one_x", in the file
			// "_old_one_x.sol" (the data folder turned "/" into "_" before code scan KS-42)
			clean("_old_one_x");
			clean(SharedObject.fileName("one_x", "/old"));
			clean(SharedObject.fileName("as2c_legacy_src"));
			var src:SharedObject = SharedObject.getLocal("as2c_legacy_src");
			src.data.v = 33;
			src.flush();
			new File(SharedObject.fileName("as2c_legacy_src")).copyTo(new File("_old_one_x"), true);
			var legacy:SharedObject = SharedObject.getLocal("one_x", "/old");
			trace(legacy.data.v);
			legacy.data.v = 34;
			trace(legacy.flush(), new File(SharedObject.fileName("one_x", "/old")).exists);

			// audit DS-02: "Slot" and "slot" are two saves, and a FAT card or Windows sees file names
			// without case: the two file names differ in more than case
			trace(SharedObject.fileName("Slot").toLowerCase() != SharedObject.fileName("slot").toLowerCase());
			clean(SharedObject.fileName("as2c_Case"));
			clean(SharedObject.fileName("as2c_case"));
			var up:SharedObject = SharedObject.getLocal("as2c_Case");
			var low:SharedObject = SharedObject.getLocal("as2c_case");
			up.data.v = "upper";
			low.data.v = "lower";
			up.flush();
			low.flush();
			trace(new File(SharedObject.fileName("as2c_Case")).exists, new File(SharedObject.fileName("as2c_case")).exists);
			// a save written with the capitals kept (before DS-02) is still read
			clean("as2c_Cased");
			clean(SharedObject.fileName("as2c_Cased"));
			new File(SharedObject.fileName("as2c_legacy_src")).copyTo(new File("as2c_Cased"), true);
			trace(SharedObject.getLocal("as2c_Cased").data.v);
		}
	}
}
