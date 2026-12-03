package
{
	// next to what the Jangaroo tests showed (T_Joo*, 2026-12-03): undefined into a String, Array's callbacks, `this` of an
	// object's function, arguments beyond the parameters, casts
	public class T_LangMore
	{
		private var kept:String = "x";

		public static function run():void
		{
			var o:Object = {a: 1, f: function():* { return this.a; }};
			var s:String = o.missing;
			trace("string", s == null, s, "" + o.missing, String(o.missing), takes(o.missing), gives(o));
			var m:T_LangMore = new T_LangMore();
			var any:* = m;
			m.kept = o.missing;
			trace("field", m.kept == null);
			any["kept"] = o.missing;
			trace("field by name", m.kept == null, o.f(), o["f"]());
			var v:Vector.<String> = Vector.<String>(["a", undefined, null]);
			trace("vector", v[1] == null, v[2] == null);
			var list:Array = [3, 1, 2];
			var u:* = list;
			var sum:int = 0;
			list.forEach(function(x:int, i:int, all:Array):void { sum += x * (i + 1) + all.length; });
			trace("forEach", sum, list.map(function(x:int, i:int, all:Array):int { return x * 10; }), list.filter(function(x:int, i:int, all:Array):Boolean { return x > 1; }));
			trace("some", list.some(function(x:int, i:int, all:Array):Boolean { return x == 2; }), list.every(function(x:int, i:int, all:Array):Boolean { return x > 1; }));
			trace("untyped", u.sort(Array.NUMERIC), u.sort(Array.NUMERIC | Array.DESCENDING), u.map(function(x:*, i:int, all:Array):String { return "n" + x; }));
			trace("sortOn", [{n: 2}, {n: 1}].sortOn("n", Array.NUMERIC)[0].n);
			list.insertAt(1, 9);
			trace("insertAt", list, list.removeAt(-1), list.removeAt(0), list);
			var f:Function = function():String { return arguments.length + ":" + arguments.join("-"); };
			trace("arguments", f(), f(1, 2), f.apply(null, [1, 2, 3]), later(m, m.joined)(7, 8));
			trace("types", 5 is int, 5.5 is int, -1 is uint, 3000000000 is int, 3000000000 is uint, u is Array);
			try
			{
				trace(T_LangMore(any) === m, T_LangMore(null), T_LangMore(list));
			}
			catch (e2:TypeError)
			{
				trace("cast", e2.errorID);
			}
			try
			{
				throw 5.5;
			}
			catch (i:int)
			{
				trace("an int");
			}
			catch (n:Number)
			{
				trace("a number", n);
			}
			var depth:Function = function down(k:int):int
			{
				var inner:Function = function():int { return k == 0 ? 0 : 1 + down(k - 1); };
				return inner();
			};
			trace("own name", depth(4));
			var key:String;
			var got:Object = {};
			for (got.key in {only: 1})
			{
			}
			trace("for in a member", got.key, key);
			out:
			{
				if (sum > 0)
				{
					break out;
				}
				trace("not here");
			}
			trace("after the block");
		}

		private static function takes(s:String):Boolean
		{
			return s == null;
		}

		private static function gives(o:Object):String
		{
			return o.missing;
		}

		public function joined():String
		{
			return kept + "/" + arguments.join(",");
		}

		private static function later(target:Object, fn:Function):Function
		{
			return function():*
			{
				return fn.apply(target, arguments);
			};
		}
	}
}
