package
{
	// An Array that gets only whole numbers in -32767..32767 keeps them as 2 bytes an item (as3rt.h
	// As3List.compact): Flixel's FlxTilemap._data, Snailiad's 4 maps of 262 144 tiles (8 MB -> 2 MB on the
	// 3DS, 2026-11-23). Everything must still behave as an Array of Numbers, and turn back into a normal
	// Array when anything else is stored or the items are moved.
	public class T_ShortArray
	{
		public static function run():void
		{
			var a:Array = new Array();
			for (var i:int = 0; i < 1000; i++)
				a.push(uint(i * 37 % 300));
			var sum:int = 0;
			for (i = 0; i < a.length; i++)
				sum += a[i];
			trace(a.length, sum, a[999], a[1000]);
			a[5] += 1;
			a[6] = a[6] - 7;
			trace(a[5], a[6], a.indexOf(37), a.lastIndexOf(0), a[1] is int, typeof a[1]);
			// a gap: undefined items
			a[1003] = 4;
			trace(a.length, a[1001], a[1002] === undefined, a[1003]);
			// the limits
			var b:Array = [];
			b.push(32767); b.push(-32767); b.push(0);
			trace(b.join(","), b[0] + b[1]);
			b.push(-32768); b.push(32768); b.push(-0); b.push(0.5);
			trace(b.join(","), 1 / b[5], b.length);
			// a string, an object, null
			var c:Array = [];
			c[0] = 1; c[1] = 2; c[2] = "3"; c[3] = null; c[4] = {x: 5};
			trace(c[0] + c[1], c[2] + c[1], c[3], c[4].x, c.length);
			// moved items
			var d:Array = [];
			for (i = 0; i < 6; i++) d.push(i);
			d.unshift(-1);
			trace(d.join(" "));
			var e:Array = []; for (i = 0; i < 6; i++) e.push(i * 2);
			trace(e.shift(), e.join(" "));
			var f:Array = []; for (i = 0; i < 6; i++) f.push(i);
			trace(f.splice(1, 2, 9, 9, 9).join(" "), f.join(" "));
			var g:Array = []; g.push(5); g.push(3); g.push(9); g.push(1);
			g.sort(Array.NUMERIC);
			trace(g.join(" "), g.reverse().join(" "), g.concat([7]).join(" "), g.slice(1, 3).join(" "));
			trace(g.pop(), g.length, g.join(" "));
			// length set
			var h:Array = []; h.push(1);
			h.length = 4;
			trace(h.length, h[3], h.join(","));
			h.length = 1;
			trace(h.length, h.join(","));
			// Number values that are whole, the same as before
			var k:Array = []; k.push(2.0); k.push(Math.floor(7.9));
			trace(k[0] * k[1], k[0] / 4, String(k[1]));
			// a Vector of int is not changed
			var v:Vector.<int> = new Vector.<int>();
			v.push(3); v.push(4);
			trace(v.length, v[0] + v[1]);
			// a big one
			var m:Array = new Array();
			for (i = 0; i < 70000; i++) m.push(i % 100);
			var t:Number = 0;
			for (i = 0; i < m.length; i++) t += m[i];
			trace(m.length, t, m[69999]);
			m.push(1.5);
			trace(m.length, m[70000], m[69998]);
		}
	}
}
