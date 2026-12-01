package
{
	import flash.errors.IOError;
	import flash.filesystem.File;
	import flash.filesystem.FileMode;
	import flash.filesystem.FileStream;

	// AIR's File (audit AUD-039): moveTo onto an existing file without overwrite throws IOError and
	// leaves BOTH files as they were; the library returned silently from copyTo and then "deleted" the
	// source by writing it empty. deleteFile removes the file (exists is false after it).
	public class T_AuditFile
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
			var src:File = File.applicationStorageDirectory.resolvePath("audit_src.txt");
			var dst:File = File.applicationStorageDirectory.resolvePath("audit_dst.txt");
			write(src, "source");
			write(dst, "dest");
			try {
				src.moveTo(dst, false);
				trace("no error");
			} catch (e:IOError) {
				trace("IOError");
			}
			trace(read(src), read(dst));
			src.moveTo(dst, true);
			trace(src.exists, dst.exists, read(dst));
			dst.deleteFile();
			trace(dst.exists);
			try {
				dst.deleteFile();
				trace("no error");
			} catch (e2:IOError) {
				trace("IOError again");
			}
		}
	}
}
