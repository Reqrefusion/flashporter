// a large ByteArray is in pages (as3/bytes.c PAGED_MIN, PAGE_BYTES 262080): every read and write over their borders
import flash.utils.ByteArray;

class T_BytesPages
{
	private static const PAGE:int = 262080;

	private static function sum(b:ByteArray):uint
	{
		var s:uint = 1;
		for (var i:int = 0; i < b.length; i++)
			s = (s * 31 + b[i]) & 0xFFFFFF;
		return s;
	}

	private static function made(n:int):ByteArray
	{
		var b:ByteArray = new ByteArray();
		for (var i:int = 0; i < n; i++)
			b.writeByte(i * 7 + (i >> 8));
		return b;
	}

	public static function run():void
	{
		var b:ByteArray = made(600000);
		trace(b.length, b.position, b[0], b[PAGE - 1], b[PAGE], b[PAGE + 1], b[599999]);
		// numbers over a border, both byte orders
		b.position = PAGE - 3;
		b.writeInt(0x12345678);
		b.writeDouble(-1234.5);
		b.position = PAGE - 3;
		trace(b.readInt().toString(16), b.readDouble(), b.position - PAGE);
		b.endian = "littleEndian";
		b.position = 2 * PAGE - 1;
		b.writeShort(-12345);
		b.position = 2 * PAGE - 1;
		trace(b.readShort(), b[2 * PAGE - 1], b[2 * PAGE]);
		// text over a border
		b.position = PAGE - 5;
		b.writeUTF("over the border");
		b.position = PAGE - 5;
		trace(b.readUTF());
		// a copy, one into another, and within itself in both directions
		var c:ByteArray = new ByteArray();
		c.writeByte(99);
		c.writeBytes(b);
		trace(c.length, c[0], sum(b) == sum(c), c[PAGE + 1] == b[PAGE]);
		var d:ByteArray = new ByteArray();
		c.position = 1;
		c.readBytes(d);
		trace(d.length, sum(d) == sum(b), c.bytesAvailable);
		var before:uint = b[1000];
		b.position = 100000;
		b.writeBytes(b, 1000, 400000); // forward, over itself
		trace(b[100000] == before, b.length, sum(b));
		b.position = 100000;
		b.readBytes(b, 0, 450000); // back, over itself
		trace(b[0] == before, b.length, sum(b));
		// what is cut off is 0 when the array grows again
		b.length = PAGE + 10;
		b.length = 3 * PAGE;
		trace(b[PAGE + 9], b[PAGE + 10], b[2 * PAGE], b[3 * PAGE - 1], b.length);
		// never written: 0, also copied over something
		var e:ByteArray = new ByteArray();
		e.length = 2000000;
		trace(e[1999999], e.length);
		c.position = 0;
		c.writeBytes(e, 0, 590000);
		trace(c[0], c[589999], c[590000] == d[589999], c.length);
		e[1500000] = 7;
		var f:* = e;
		f[1500001] = 300;
		trace(e[1500000], f[1500001], e[1499999]);
		// compressed and back; as an object; as a text
		var g:ByteArray = made(700000);
		var was:uint = sum(g);
		g.compress();
		g.uncompress();
		trace(g.length, sum(g) == was);
		var h:ByteArray = new ByteArray();
		h.writeObject(g);
		h.position = 0;
		var k:ByteArray = h.readObject() as ByteArray;
		trace(k.length, sum(k) == was);
		var t:ByteArray = new ByteArray();
		for (var i:int = 0; i < 60000; i++)
			t.writeUTFBytes("0123456789");
		var s:String = t.toString();
		trace(s.length, s.substr(PAGE - 2, 6), t.length);
		t.clear();
		trace(t.length, t.position, s.charAt(599999));
		t.writeUTFBytes("small again");
		trace(t.toString(), t.length);
		try {
			e.position = 1999998;
			e.readInt();
		} catch (err:Error) {
			trace(err.name, e.position);
		}
	}
}
