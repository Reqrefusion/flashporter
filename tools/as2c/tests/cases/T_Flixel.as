package
{
	import org.flixel.*;

	// translated code working with Flixel (the game's own, translated: tools/flixel_src 2.55): group members
	// changed in place, setAll by name, fields and methods a game adds to Flixel (with initial values: TF_Object,
	// TF_Group), values by name. Before the split from flixel-3ds (2026-11-27) it ran on the engine's C Flixel.
	public class T_Flixel
	{
		public static function run():void
		{
			var g:TF_Group = new TF_Group();
			var a:TF_Object = new TF_Object(1, 2, 3, 4);
			var b:TF_Object = new TF_Object(5, 6);
			g.add(a);
			g.add(b);
			trace(g.length, g.members.length);
			var m:Array = g.members;
			m.splice(0, 0, m.pop());
			trace((g.members[0] as FlxObject).x);
			g.setAll("x", 9);
			trace(a.x, b.x);
			trace(a.tag, a.sfx == null);
			a.sfx["jump"] = 1;
			trace(a.sfx.jump);
			var u:* = a;
			u.y = 11;
			trace(a.y, u.width);
			trace(FlxObject.ANY, a.velocity.x);
			var p:FlxPoint = new FlxPoint(1, 2);
			var q:* = p;
			q.x += 1;
			trace(p.x);
			var holder:Object = {obj: b};
			holder.obj.x = 4;
			trace(b.x);
			g.move_to_front(b);
			trace((g.members[1] as FlxObject).x);
			var ug:* = g;
			ug.move_to_front(a);
			ug.shuffle_last();
			trace((g.members[1] as FlxObject).x);
			trace((g.members[0] as FlxObject).x);
			// a Flixel method on an object expression with a side effect: k++ must run once and kill
			// the first object only (the C Flixel's CALL0 macro used the object twice)
			var objs:Array = [a, b];
			var k:int = 0;
			(objs[k++] as FlxObject).kill();
			trace(k, a.alive, b.alive);
		}
	}
}
