package
{
	import shadowpkg.SP_Helper;

	// What as2c left as AS2C_TODO in the games until 2026-11-20, each as Flash does it: an E4X filter
	// naming a child (LevelUp: npc_list.(ID == n)), a local named like a package (Anodyne: data.push),
	// class objects and prototypes as dynamic objects (Haxe's Boot: Math.NaN = ..., Array.prototype),
	// Vector.<T>(array), `x as c` with a Class value, JSON, QName, `length` in a static method.
	public class T_LangGaps
	{
		public static function run():void
		{
			var x:XML = <r><n><ID>1</ID><NAME>a</NAME></n><n><ID>2</ID><NAME>b</NAME></n></r>;
			trace(x.n.(ID == 2).NAME.toString(), x..NAME.length());

			var shadowpkg:Array = [];
			shadowpkg.push(7);
			trace(shadowpkg.length, shadowpkg[0], SP_Helper.push(1));

			Math.extraConst = 4;
			trace(Math.extraConst);
			Array.prototype.twice = function():int
			{
				return this.length * 2;
			};
			var arr:* = [1, 2, 3];
			trace(arr.twice(), arr.indexOf(2));
			var cca:* = String.prototype.charCodeAt;
			trace(cca.call("A", 0));

			var v:Vector.<Number> = Vector.<Number>([1, "2", 3.5]);
			trace(v.length, v[1] + 1);

			var k:Class = LG_Box;
			var o:* = new LG_Box();
			trace((o as k) != null, ("s" as k) == null);

			var j:Object = JSON.parse('{"a":[1,2,{"b":"c"}],"d":true}');
			trace(j.a[2].b, j.d, JSON.stringify({x: 1}));

			trace(LG_Box.count(), new QName("u", "n").toString());

			// AVM2 add: a null String with a number adds numbers (Flixel's arrayToCSV: var csv:String;
			// csv += index), with a string it concatenates "null"
			var csv:String;
			csv += 41;
			csv += ", " + 7;
			var t:String;
			var u:String;
			trace(csv, t + "x", 3 + u, "a" + u);
			// a null String compared: == a number is false (null is only == undefined); < > as numbers
			// (null -> 0), strcmp crashed on it
			var n:String;
			var z:String = "0";
			trace(n == 0, n != 0, z == 0, n < "a", "b" > "a", n <= n, n < "5");
			// a member of a null String: TypeError #1009 (it read as "" before)
			var caught:String = "";
			try {
				trace(n.length);
			} catch (e1:TypeError) {
				caught += e1.errorID;
			}
			try {
				trace(n.charAt(0));
			} catch (e2:TypeError) {
				caught += " " + e2.errorID;
			}
			trace(caught, z.length, z.charAt(0));
			// Anodyne's DH.lk: Registry.DIALOGUE["misc"]["any"][scene].dialogue[pos] (the title screen read
			// "undefined C undefined")
			var dlg:Object = {};
			dlg["misc"] = LG_Data.misc;
			var lk:String = dlg["misc"]["any"]["title"].dialogue[1];
			trace(lk, dlg["misc"]["any"]["title"].dialogue.length, LG_Data.misc.any.title.dialogue[2]);
		}
	}
}
