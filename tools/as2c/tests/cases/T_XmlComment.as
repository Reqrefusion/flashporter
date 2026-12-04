package {
	/** comments and processing instructions where no element follows them (Level Up!'s scenes, 2026-12-04) */
	public class T_XmlComment {
		public static function run():void {
			var x:XML = new XML("<?xml version='1.0'?><!-- a --><r><s n='1'><f><!-- b --> <!-- </f> --></f></s><s n='2'/>" +
				"<!-- c --><s n='3'>one<!-- d -->two</s><s n='4'><t/><?go on?></s><s n='5'><!-- e --><t>x</t></s><!-- f --></r>");
			trace(x.name(), x.s.length(), x.children().length());
			for each (var s:XML in x.s) {
				trace(s.@n, s.elements().length(), s.text().toString());
			}
			trace(x.s[0].f.length(), x.s[0].f.children().length(), x.s[4].t);
		}
	}
}
