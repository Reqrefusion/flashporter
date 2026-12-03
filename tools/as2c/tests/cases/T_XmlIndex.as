package
{
	// XML as a function and child(index) (Level Up!, 2026-12-03). Its talks are scenes of events: scene.child(0).* are the
	// lines, and behind the last one comes XML("<break />"). The first was an empty list, the second the address of the
	// characters used as an XML object: the game crashed at its first talk.
	public class T_XmlIndex
	{
		public static function run():void
		{
			var s:XML = <scene name="intro"><event><wait time="2"/><speak>hello</speak></event><event><end/></event></scene>;
			var i:int = 0;
			var lines:XMLList = s.child(i).*;
			trace(lines.length(), lines[0].name(), lines[1].toString());
			trace(s.child(1).*.length(), s.child(1).*[0].name(), s.child(2).length(), s.child("event").length());
			trace(next(lines, 1).name(), next(lines, 2).name(), next(lines, 2).@time == "3");
			var t:String = "<a><b>1</b></a>";
			trace(XML(t).b, XML(s).@name, XML(s) == s);
			var any:* = "<c>2</c>";
			trace(XML(any).toString());
			// for each over attributes(): XML nodes with a name and a text
			var args:Array = new Array();
			var a:XML;
			for each (a in XML("<quake intensity='0.005' time='2' to='all'/>").attributes())
			{
				args.push(a);
				trace(a.name(), a, a.toXMLString());
			}
			quake.apply(null, args);
			var one:* = [5], none:* = [], two:* = [1, 2], o:* = {a: 1};
			trace(Number(one), Number(none), Number(two), Number(o));
		}

		private static function quake(intensity:Number, time:Number, to:String):void
		{
			trace(intensity * 2, time + 1, to.length);
		}

		private static function next(lines:XMLList, at:int):XML
		{
			if (at < lines.length())
			{
				return lines[at];
			}
			return XML("<break time='3' />");
		}
	}
}
