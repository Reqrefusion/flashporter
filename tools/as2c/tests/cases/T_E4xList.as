package
{
	// E4X on an XMLList and {expressions} in XML literals (Snailiad's save, 2026-11-22). Snailiad keeps its
	// save in saveData.xml.vars (an XMLList of one element) and writes vars.savex = start on a new game;
	// that was a member write on an Array, lost, so the player started at 0, 0 outside the world. Its
	// save point writes <savex>{param1}</savex>, which kept "{param1}" as text.
	public class T_E4xList
	{
		public static function run():void
		{
			var x:XML = <save><vars/></save>;
			var v:XMLList = x.vars;
			v.savex = 32;
			v.savey = 48;
			trace(int(v.savex) + int(v.savey), x.vars.savex.length());
			trace(int(x.vars.savex));
			v.savex = 5; // replaced, not added
			trace(v.savex.length(), int(v.savex));
			var n:int = 7;
			var s:String = "a<b";
			var e:XML = <item id={n}>{s}</item>;
			trace(e.@id, e.toString());
			trace(e.toXMLString());
			var w:XML = <vars/>;
			w.appendChild(<savex>{n * 2}</savex>);
			w.appendChild(<on>{n > 3}</on>);
			trace(int(w.savex), w.on);
			var inner:XML = <k>v</k>;
			var o:XML = <outer>{inner}</outer>;
			trace(o.k, o.children().length());
			// a method of the list is the method of its element, not a child of that name
			v.appendChild(<z>1</z>);
			trace(int(x.vars.z), v.child("savex").length());
		}
	}
}
