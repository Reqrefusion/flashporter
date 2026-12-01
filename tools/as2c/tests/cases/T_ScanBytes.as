package
{
	import flash.utils.ByteArray;

	// Code scan 2026-11-27 KS-46: readUTFBytes / readUTF kept a UTF-8 byte order mark at the start as text
	// (toString drops it, as Flash's readUTFBytes does). The position still moves past all the bytes.
	// KS-47: readObject read nested values by calling itself, without a limit: a small damaged save
	// overflowed the C stack. ADAPTATION: past 200 levels it is Error #2006.
	public class T_ScanBytes
	{
		public static function run():void
		{
			var b:ByteArray = new ByteArray();
			b.writeByte(0xEF);
			b.writeByte(0xBB);
			b.writeByte(0xBF);
			b.writeUTFBytes("hi");
			b.position = 0;
			var s:String = b.readUTFBytes(5);
			trace(s, s.length, b.position, b.toString().length);
			var u:ByteArray = new ByteArray();
			u.writeShort(5);
			u.writeBytes(b, 0, 5);
			u.position = 0;
			s = u.readUTF();
			trace(s, s.length, u.position);

			// KS-47: Arrays in Arrays, 10 and 100000 deep (AMF3: 09 03 01 = an Array of one item, no names)
			trace(nested(10), nested(100000));
		}

		private static function nested(depth:int):String
		{
			var a:ByteArray = new ByteArray();
			for (var i:int = 0; i < depth; i++) {
				a.writeByte(0x09);
				a.writeByte(0x03);
				a.writeByte(0x01);
			}
			a.writeByte(0x01); // null
			a.position = 0;
			try {
				var v:* = a.readObject();
				var n:int = 0;
				while (v is Array) {
					v = v[0];
					n++;
				}
				return "depth " + n;
			} catch (e:Error) {
				return "error " + e.errorID;
			}
			return "";
		}
	}
}
