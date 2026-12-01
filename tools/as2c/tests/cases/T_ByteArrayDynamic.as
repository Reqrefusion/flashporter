// A ByteArray used through an untyped reference (*, Object): length, position, bytesAvailable, endian and
// b[i] read and written by name (as3rt.c dyn_get_in / dyn_set_in). Snailiad's save code read data.length
// through `*`: "no such member (read): ByteArray.length", undefined, and the game ended (2026-11-21).
import flash.utils.ByteArray;

public class T_ByteArrayDynamic
{
	private static function fill(o:*):void
	{
		o.writeInt(0x01020304);
		o.writeUTFBytes("hey");
	}

	public static function run():void
	{
		var b:ByteArray = new ByteArray();
		var o:* = b;
		fill(o);
		trace(o.length, o.position, o.bytesAvailable, o.endian);
		o.position = 0;
		trace(o.bytesAvailable, o[0], o[3], o[4]);
		o[1] = 250;
		trace(b[1], o.readInt());
		o.length = 2;
		trace(b.length, o.length);
		o.endian = "littleEndian";
		o.position = 0;
		o.length = 0;
		o.writeShort(258);
		o.position = 0;
		trace(o[0], o[1], o.readShort(), o.endian);
		var x:Object = b;
		trace(x.length, x["length"], x["0"]);
	}
}
