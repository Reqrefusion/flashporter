package
{
	import flash.errors.EOFError;
	import flash.utils.ByteArray;

	// flash.utils.ByteArray (as3/bytes.c). Expected values: the Flash rules (big-endian by default,
	// writeUTF = 2-byte length + UTF-8, EOFError #2030 past the end, length = n clips the position,
	// writeObject / readObject a deep copy, zlib data from Python's zlib.compress inflated).
	public class T_ByteArray
	{
		public static function run():void
		{
			var b:ByteArray = new ByteArray();
			b.writeInt(-2);
			b.writeShort(65535);
			b.writeByte(200);
			b.writeUTF("héllo");
			b.writeDouble(1.5);
			b.writeBoolean(true);
			trace(b.length, b.position, b.endian);
			b.position = 0;
			trace(b.readInt(), b.readShort(), b.readUnsignedByte(), b.readUTF(), b.readDouble(), b.readBoolean(), b.bytesAvailable);
			trace(b[0], b[3], b[4]);
			var l:ByteArray = new ByteArray();
			l.endian = "littleEndian";
			l.writeInt(1);
			l.writeFloat(0.5);
			l.position = 4;
			trace(l[0], l[3], l.readFloat());
			try { b.readByte(); } catch (e:EOFError) { trace(e.errorID); }
			b.length = 2;
			trace(b.length, b.position);
			b[5] = 300;
			trace(b.length, b[5], b[4]);

			var o:ByteArray = new ByteArray();
			var src:Object = {a: [1, "x", null], b: true};
			o.writeObject(src);
			o.position = 0;
			var c:Object = o.readObject();
			src.a[1] = "changed";
			trace(c.a[1], c.a.length, c.b, c.a[2]);

			var z:ByteArray = new ByteArray();
			var codes:Array = [120, 156, 203, 72, 205, 201, 201, 87, 200, 192, 32, 211, 114, 50, 43, 82, 115, 160, 20, 0, 7, 128, 13, 249];
			for (var i:int = 0; i < codes.length; i++)
				z.writeByte(codes[i]);
			z.uncompress();
			trace(z.toString(), z.length);
			z.compress();
			z.uncompress();
			trace(z.readUTFBytes(5), z.bytesAvailable);
		}
	}
}
