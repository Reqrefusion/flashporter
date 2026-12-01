package
{
	// The write barrier of the incremental collection (as3/as3.h, 2026-11-22): objects that already exist are
	// moved from one holder to another again and again (an Array, an object's field, an Object's property, a
	// closure's variable), each old place emptied, with new blocks made in between. Without the barrier the
	// [incremental] run fails: a holder the marking had already scanned gets an object whose only other place
	// is then emptied, and the collection would free it (AS3_GC_VERIFY reports it, or the sums go wrong).
	public class T_GcMove
	{
		public var item:Object;
		public var next:T_GcMove;

		public static function run():void
		{
			var a:Array = [];
			var b:Array = [];
			for (var i:int = 0; i < 300; i++)
				b.push({v: i});
			var garbage:Array;
			for (var round:int = 0; round < 40; round++) {
				// (each old place set to null: pop() would leave the object past the end, where it is still seen)
				for (var j:int = 0; j < b.length; j++) {
					a.push(b[j]);
					b[j] = null;
					garbage = [round, i, "x" + round]; // new blocks: the marking goes on in between
				}
				b.length = 0;
				var t:Array = a;
				a = b;
				b = t;
			}
			var sum:int = 0;
			for each (var o:Object in b)
				sum += o.v;
			trace(b.length, a.length, sum);
			// through the fields of objects
			var h1:T_GcMove = new T_GcMove();
			var h2:T_GcMove = new T_GcMove();
			var chain:T_GcMove = null;
			for (i = 0; i < 200; i++) {
				var n:T_GcMove = new T_GcMove();
				n.item = {v: i};
				n.next = chain;
				chain = n;
			}
			h1.next = chain;
			chain = null;
			for (round = 0; round < 30; round++) {
				var from:T_GcMove = round % 2 == 0 ? h1 : h2;
				var to:T_GcMove = round % 2 == 0 ? h2 : h1;
				while (from.next != null) {
					var m:T_GcMove = from.next;
					from.next = m.next;
					m.next = to.next;
					to.next = m;
					garbage = [round, "z" + round]; // (not m: a new block holding it would keep it)
				}
			}
			sum = 0;
			var count:int = 0;
			for (var p:T_GcMove = h1.next != null ? h1.next : h2.next; p != null; p = p.next) {
				sum += p.item.v;
				count++;
			}
			trace(count, sum);
			// through an Object's properties and a closure's variable
			var bag:Object = {};
			var held:Object = {v: 7};
			var take:Function = function(x:Object):Object {
				var old:Object = held;
				held = x;
				return old;
			};
			for (i = 0; i < 400; i++) {
				bag["k" + (i % 5)] = take({v: i});
				garbage = ["y" + i];
			}
			sum = 0;
			for (var k:String in bag)
				sum += bag[k].v;
			trace(sum, held.v);
		}
	}
}
