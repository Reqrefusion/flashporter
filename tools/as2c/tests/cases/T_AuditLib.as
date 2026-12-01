package
{
	import flash.events.Event;
	import flash.events.EventDispatcher;
	import flash.net.URLVariables;
	import flash.xml.XMLNode;

	// Library cases from the code audit's module list (../flixel-3ds/audit/MODULE_FINDINGS.md, AS3 library). Flash Player:
	//   JSON.parse refuses "01", "1." and "\q" (SyntaxError); JSON.stringify of a cycle is an error, not
	//   a stack overflow
	//   encodeURIComponent of a character outside the BMP: its 4 UTF-8 bytes
	//   URLVariables decodes %XX as UTF-8
	//   dispatchEvent(null): TypeError #2007
	//   XMLNode.toString writes the attributes and the children
	public class T_AuditLib
	{
		private static function parses(text:String):String
		{
			try {
				return String(JSON.parse(text));
			} catch (e:SyntaxError) {
				return "SyntaxError";
			}
			return "";
		}

		public static function run():void
		{
			trace(parses("01"), parses("1."), parses('"\\q"'), parses("[1,2]"), parses('"\\u0041"'));
			var o:Object = {a: 1};
			o.self = o;
			try {
				JSON.stringify(o);
				trace("no error");
			} catch (e:Error) {
				trace("cycle", e is TypeError);
			}

			var smile:String = String.fromCharCode(0xD83D, 0xDE00);
			trace(encodeURIComponent(smile), encodeURIComponent("ü"), decodeURIComponent("%F0%9F%98%80") == smile);

			var v:URLVariables = new URLVariables("name=%C3%BC&x=a+b");
			trace(v.name == "ü", v.x);

			var d:EventDispatcher = new EventDispatcher();
			try {
				d.dispatchEvent(null);
				trace("no error");
			} catch (e2:TypeError) {
				trace("dispatchEvent(null)", e2.errorID);
			}

			var root:XMLNode = new XMLNode(1, "a");
			root.attributes.k = "v";
			root.appendChild(new XMLNode(1, "b"));
			root.appendChild(new XMLNode(3, "text"));
			trace(root.toString());
		}
	}
}
