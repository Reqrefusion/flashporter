package
{
	import flash.utils.ByteArray;

	// ByteArray.writeObject writes AMF3 as Flash does (2026-11-22: a format of this runtime only),
	// readObject reads it back as a deep copy; a Vector checks its bounds and its fixed length.
	public class T_AmfVector
	{
		private static function hex(v:*):String
		{
			var b:ByteArray = new ByteArray();
			b.writeObject(v);
			var s:String = "";
			for (var i:int = 0; i < b.length; i++)
				s += (b[i] < 16 ? "0" : "") + b[i].toString(16);
			return s;
		}

		private static function copy(v:*):*
		{
			var b:ByteArray = new ByteArray();
			b.writeObject(v);
			b.position = 0;
			return b.readObject();
		}

		private static function err(f:Function):String
		{
			try {
				f();
			} catch (e:RangeError) {
				return "RangeError " + e.errorID;
			}
			return "no error";
		}

		public static function run():void
		{
			// AMF3 bytes (the AMF3 specification's markers and U29 integers)
			trace(hex(undefined), hex(null), hex(false), hex(true));
			trace(hex(1), hex(-1), hex(300), hex(268435455), hex(268435456));
			trace(hex(1.5), hex("hi"), hex(""));
			trace(hex([1, "a", "a"]));
			trace(hex({a: 1}));

			// a deep copy that keeps shared objects shared
			var inner:Array = [1, 2];
			var o:Object = {k: inner, n: "x", f: 2.25};
			o.j = inner;
			var c:Object = copy(o);
			trace(c.k != inner, c.k == c.j, c.k.length, c.n, c.f);
			var cyc:Object = {name: "loop"};
			cyc.self = cyc;
			var cc:Object = copy(cyc);
			trace(cc.self == cc, cc.name);
			var x:XML = <a b="1"><c>t</c></a>;
			var xc:XML = copy(x) as XML;
			// a new object (!==): E4X == compares XML by content, a copy is == to the original (T_XmlEqualsE4X)
			trace(xc !== x, xc.@b, xc.c);
			var box:Box = new Box();
			box.size = 9;
			var bc:Object = copy(box);
			trace(bc is Box, bc.size);
			var bytes:ByteArray = new ByteArray();
			bytes.writeByte(7);
			var bcopy:ByteArray = copy(bytes) as ByteArray;
			trace(bcopy != bytes, bcopy.length, bcopy[0]);
			trace(copy("a\u0000b").length, copy(-0.5), copy([]).length);

			// Vector bounds and fixed length
			var v:Vector.<int> = new Vector.<int>(3);
			trace(err(function():void { var n:int = v[3]; }), err(function():void { v[5] = 1; }));
			v[3] = 4; // the next index: grows
			trace(v.length, v[3], v.fixed);
			var f:Vector.<int> = new Vector.<int>(2, true);
			trace(f.fixed, err(function():void { f.push(1); }), err(function():void { f.length = 5; }),
				err(function():void { f.pop(); }), err(function():void { f[2] = 1; }));
			f[1] = 8;
			trace(f[1], f.length);
			f.fixed = false;
			f.push(3);
			trace(f.length, f[2]);
			var lit:Vector.<String> = new <String>["a", "b"];
			trace(err(function():void { var s:String = lit[2]; }));
			var arr:Array = [1];
			trace(arr[5], arr.length); // an Array: undefined, no error
		}
	}
}
