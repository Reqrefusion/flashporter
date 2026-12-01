package
{
	import flash.filesystem.File;
	import flash.filesystem.FileMode;
	import flash.filesystem.FileStream;

	// Code scan 2026-11-27 KS-42: the data folder's file name turned every byte other than letters,
	// digits, - _ . into '_', so the files "scan/one.txt" and "scan_one.txt" were the same file.
	public class T_ScanFile
	{
		private static function write(f:File, text:String):void
		{
			var s:FileStream = new FileStream();
			s.open(f, FileMode.WRITE);
			s.writeUTFBytes(text);
			s.close();
		}

		private static function read(f:File):String
		{
			var s:FileStream = new FileStream();
			s.open(f, FileMode.READ);
			var t:String = s.readUTFBytes(s.bytesAvailable);
			s.close();
			return t;
		}

		public static function run():void
		{
			var a:File = File.applicationStorageDirectory.resolvePath("scan/one.txt");
			var b:File = File.applicationStorageDirectory.resolvePath("scan_one.txt");
			var c:File = File.applicationStorageDirectory.resolvePath("scan:one.txt");
			write(a, "slash");
			write(b, "underscore");
			write(c, "colon");
			trace(read(a), read(b), read(c));
			a.deleteFile();
			trace(a.exists, b.exists, read(b));
			b.deleteFile();
			c.deleteFile();
			trace(b.exists, c.exists);
		}
	}
}
