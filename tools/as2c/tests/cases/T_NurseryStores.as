package
{
	import flash.utils.Dictionary;

	// 2026-11-27 (as3gc.c the nursery): young objects stored into OLD ones by every kind of store. The
	// [nursery] run makes a minor collection at every allocation and checks each against a full marking: a
	// store that is not noted frees a young object that an old one still holds (GC VERIFY stops the test).
	// The stores are made in a function of their own and the objects are used after other calls: the stack
	// (scanned conservatively) must not keep them by chance, or a missing note would not show.
	public class T_NurseryStores
	{
		public static var holder:T_NurseryStores;
		public var child:T_NurseryStores;
		public var other:*;
		public var list:Array;
		public var vec:Vector.<T_NurseryStores>;
		public var dict:Dictionary;
		public var id:int;
		public var fn:Function;

		public function T_NurseryStores(id:int = 0)
		{
			this.id = id;
		}

		private static function junk(n:int):int
		{
			var sum:int = 0;
			for (var i:int = 0; i < n; i++)
				sum += new T_NurseryStores(i).id + deep(8);
			return sum;
		}

		// calls that write over the stack where the stores were made
		private static function deep(n:int):int
		{
			var a:int = n, b:int = n * 2, c:int = n * 3, d:int = n * 4;
			return n <= 0 ? 0 : deep(n - 1) + a + b - c - d + n * 2;
		}

		private static function chain(depth:int):T_NurseryStores
		{
			var head:T_NurseryStores = null;
			for (var i:int = 0; i < depth; i++) {
				var n:T_NurseryStores = new T_NurseryStores(i);
				n.child = head;
				head = n;
			}
			return head;
		}

		private static function count(n:T_NurseryStores):int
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
			holder.child = chain(30);              // a typed field
			holder.other = chain(20);              // an untyped (Any) field
			holder.list[round] = chain(10);        // an Array item
			holder.vec.push(chain(5));             // a Vector item
			holder.dict["k" + round] = chain(4);   // a Dictionary value
			var captured:T_NurseryStores = chain(3);
			holder.fn = function ():int { return count(captured); }; // a closure scope
		}

		private static function sum(round:int):int
		{
			return count(holder.child) + count(holder.other as T_NurseryStores) + count(holder.list[round]) +
				count(holder.vec[round]) + count(holder.dict["k" + round]) + holder.fn();
		}

		public static function run():void
		{
			holder = new T_NurseryStores(-1);
			holder.list = [];
			holder.vec = new Vector.<T_NurseryStores>();
			holder.dict = new Dictionary();
			junk(50); // holder and its containers are old now
			NativeGc.frameEnd(); // ... and no longer fresh (scanned whole by every minor collection)
			var total:int = 0;
			for (var round:int = 0; round < 20; round++) {
				store(round);
				junk(40);
				total += sum(round);
				NativeGc.frameEnd(); // the runtime's blocks of this round are not fresh any more
			}
			var all:int = 0;
			for (var r:int = 0; r < 20; r++)
				all += count(holder.list[r]) + count(holder.vec[r]) + count(holder.dict["k" + r]);
			trace("total", total, "kept", all, "last", count(holder.child), holder.fn());
		}
	}
}
