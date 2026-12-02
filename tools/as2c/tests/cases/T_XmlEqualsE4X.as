package
{
	// E4X equality (ECMA-357 11.5.1) beside T_XmlEqualsBool: XML against XML, XMLList against XMLList,
	// attributes against a Boolean, a typed Boolean, XML held in an Object. Each was false (identity, or a
	// number comparison of the text); Anodyne's KeyBlock reads xml.@alive == true (2026-12-02)
	public class T_XmlEqualsE4X
	{
		public static function run():void
		{
			var x:XML = <r a="true" n="5" f="false"><p>5</p><q>5</q><t>true</t><c><d/></c><c><d/></c><e><d/><d/></e></r>;
			var y:XML = <r><p>5</p><p>6</p></r>;
			trace("xml==xml simple", x.p == x.q, x.p[0] == x.q[0], x.p == y.p[0], x.p == y.p);
			trace("xml==xml complex", x.c[0] == x.c[1], x.c[0] == x.e[0]);
			trace("attr==bool", x.@a == true, x.@a != true, x.@f == false, x.@a == "true", x.@n == 5, x.@missing == true);
			trace("attr strict", x.@a === true);
			trace("list two", x.c == x.c, x.c == x.p);
			trace("bool var", x.t == true, x.t != false, x.p == 5);
			var b:Boolean = true;
			trace("typed bool", x.t == b, b == x.t);
			var o:Object = x.t;
			trace("as object", o == true, o == "true");
			trace("cond", x.t == true ? "y" : "n");
			trace("filter", x.c.(d == "").length());
			trace("strict", x.p === x.p, x.p[0] === x.p[0]);
		}
	}
}
