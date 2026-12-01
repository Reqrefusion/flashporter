package
{
	// 2026-11-27 (as3gc.c CARDS): a store into a BIG old block makes the next minor collection scan only the
	// 256 bytes around the place. Young objects are stored into a big old Array, then moved to other cards
	// by unshift and splice (C code that moves the values without the barrier: it must give the block to
	// as3_gc_remember_block). The [nursery] runs check every minor collection against a full marking.
	public class T_NurseryCards
	{
		public static var big:Array;
		public var child:T_NurseryCards;
		public var id:int;

		public function T_NurseryCards(id:int = 0)
		{
			this.id = id;
		}

		private static function junk(n:int):int
		{
			var sum:int = 0;
			for (var i:int = 0; i < n; i++)
				sum += new T_NurseryCards(i).id + deep(8);
			return sum;
		}

		// calls that write over the stack where the stores were made
		private static function deep(n:int):int
		{
			var a:int = n, b:int = n * 2, c:int = n * 3, d:int = n * 4;
			return n <= 0 ? 0 : deep(n - 1) + a + b - c - d + n * 2;
		}

		private static function chain(depth:int):T_NurseryCards
		{
			var head:T_NurseryCards = null;
			for (var i:int = 0; i < depth; i++) {
				var n:T_NurseryCards = new T_NurseryCards(i);
				n.child = head;
				head = n;
			}
			return head;
		}

		private static function count(n:T_NurseryCards):int
		{
			var k:int = 0;
			while (n != null) {
				k += n.id;
				n = n.child;
			}
			return k;
		}

		private static function store(round:int):void
		{
			big[1500 + round] = chain(6); // a card far into the block
			big[40] = chain(5);           // then moved 320 bytes on, out of its card
			for (var i:int = 0; i < 40; i++)
				big.unshift(-i);
			big.unshift(7);
			big.shift();
		}

		public static function run():void
		{
			big = [];
			for (var i:int = 0; i < 2000; i++)
				big.push(i * 0.5);
			junk(50); // the Array and its items are old now
			NativeGc.frameEnd(); // ... and no longer fresh (scanned whole by every minor collection)
			var total:int = 0;
			for (var round:int = 0; round < 20; round++) {
				store(round);
				junk(40);
				total += count(big[80]) + count(big[1540 + round]);
				big.splice(0, 40); // back: moved down again
				junk(10);
				total += count(big[40]) + count(big[1500 + round]);
			}
			var kept:int = 0;
			for (var r:int = 0; r < 20; r++)
				kept += count(big[1500 + r]);
			trace("total", total, "kept", kept, "last", count(big[40]), big.length);
		}
	}
}
