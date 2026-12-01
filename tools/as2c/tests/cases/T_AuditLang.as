package
{
	import auditpkg.auditTwice;

	// Converter cases from the code audit's module list (../flixel-3ds/audit/MODULE_FINDINGS.md, converter):
	//   array / object literal items, trace arguments: left to right (C leaves argument order open)
	//   a loop condition that needs statements before it (an E4X filter) is evaluated on every test
	//   an XML literal keeps the spaces in its text
	//   a package function called by its full name
	//   Number.toString(radix) of Infinity / NaN / a huge number
	public class T_AuditLang
	{
		private static var c:int = 0;

		private static function n():int
		{
			return ++c;
		}

		public static function run():void
		{
			trace([n(), n(), n()]);
			var o:Object = {a: n(), b: n()};
			trace(o.a, o.b);
			trace(n(), n(), n());

			var x:XML = <r><i id="a"/><i id="a"/><i id="b"/></r>;
			var k:int = 0;
			while (x.i.(@id == "a").length() > 0) {
				delete x.i[0];
				if (++k > 5)
					break;
			}
			trace("while", k, x.i.length());
			x = <r><i id="a"/><i id="a"/><i id="b"/></r>;
			k = 0;
			do {
				delete x.i[0];
				if (++k > 5)
					break;
			} while (x.i.(@id == "a").length() > 0);
			trace("do", k, x.i.length());
			x = <r><i id="a"/><i id="a"/><i id="b"/></r>;
			for (k = 0; x.i.(@id == "a").length() > 0 && k < 6; k++)
				delete x.i[0];
			trace("for", k, x.i.length());

			var t:XML = <a>Hello, world!</a>;
			trace(t.toString());

			trace(auditpkg.auditTwice(3), auditTwice(4));

			var inf:Number = 1 / 0;
			trace(inf.toString(16), (-inf).toString(2), (0 / 0).toString(16), (255).toString(16), (1e21).toString(36) != "0");
		}
	}
}
