package
{
	import flash.net.SharedObject;
	import flash.utils.ByteArray;

	// A ByteArray in a SharedObject comes back as a ByteArray with the same bytes. It was written as an
	// empty Object: Snailiad keeps its whole save in one (data.z), so no save could ever be continued
	// (2026-11-23). SharedObject.encode / decode are the library's file form (lib/flash/net/SharedObject.as).
	public class T_SharedObjectBytes
	{
		public static function run():void
		{
			var small:ByteArray = new ByteArray();
			small.writeByte(0); small.writeByte(1); small.writeByte(127); small.writeByte(128); small.writeByte(255);
			trace(SharedObject.encode(small), small[2], small[3], small[4]);
			var ba:ByteArray = new ByteArray();
			for (var i:int = 0; i < 256; i++)
				ba.writeByte(i);
			ba.writeUTFBytes("çığ<x/>");
			var text:String = SharedObject.encode({z: ba, y: "sum", n: 3});
			var back:Object = SharedObject.decode(text, [0]);
			var z:ByteArray = back.z as ByteArray;
			trace(back.z is ByteArray, z.length, ba.length, z.position, back.y, back.n);
			var same:Boolean = true;
			for (i = 0; i < ba.length; i++)
				if (z[i] != ba[i])
					same = false;
			trace(same, z[0], z[127], z[128], z[255]);
			z.position = 256;
			trace(z.readUTFBytes(z.length - 256));
			var empty:Object = SharedObject.decode(SharedObject.encode({e: new ByteArray()}), [0]);
			trace(empty.e is ByteArray, empty.e.length);
			// 2026-11-26: the hex digits are made and read in C (NativeFile.hexOf / bytesOfHex). Text before
			// them that is not ASCII (positions are UTF-16 units), capital digits, and digits that are not
			// hex (read as before: parseInt of each pair)
			var mixed:Array = SharedObject.decode(SharedObject.encode(["çığ€", small, "après"]), [0]) as Array;
			var mb:ByteArray = mixed[1] as ByteArray;
			trace(mixed[0], mb.length, mb[0], mb[3], mb[4], mixed[2]);
			var caps:ByteArray = SharedObject.decode("b3:0AfF7e", [0]) as ByteArray;
			trace(caps.length, caps[0], caps[1], caps[2], caps.position);
			var odd:ByteArray = SharedObject.decode("b2:0g10", [0]) as ByteArray;
			trace(odd.length, odd[0], odd[1]);
			var so:SharedObject = SharedObject.getLocal("as2c_bytes_test");
			so.data.z = ba;
			trace(so.flush(), so.data.z is ByteArray);
		}
	}
}
