package
{
	// E4X edge cases found by the code audit (../flixel-3ds/audit/CODE_AUDIT_REPORT.md AUD-001, AUD-002, AUD-003,
	// AUD-036). Flash Player (ECMA-357):
	//   delete x.name     removes every child element of that name (Snailiad's save deletes
	//                     <mapData> before it appends a new one; without it the save grew a second one)
	//   delete x.@attr    removes the attribute
	//   x.b = [1, 2]      a value that is not XML is converted to a String: <b>1,2</b>
	//   x.c = null        ToString(null): <c>null</c>
	//   appendChild(5)    a value that is not XML becomes a text node "5"
	public class T_AuditXml
	{
		public static function run():void
		{
			var x:XML = <save><mapData><k/></mapData><keep a="1" b="2"/><mapData/></save>;
			delete x.mapData;
			trace(x.mapData.length(), x.children().length());
			x.appendChild(<mapData><k/></mapData>);
			trace(x.mapData.length());
			trace(delete x.nothing);

			var z:XML = <a p="1" q="2"/>;
			delete z.@p;
			trace(String(z.@p) == "", z.toXMLString().indexOf("p=") < 0, z.@q);

			var o:Object = x;
			delete o.keep;
			trace(x.keep.length(), x.children().length());

			var y:XML = <a/>;
			y.appendChild(5);
			y.appendChild(true);
			trace(y.toString());

			var w:XML = <a/>;
			w.b = [1, 2];
			trace(w.b.length(), w.b);
			w.c = null;
			trace(w.c.length(), w.c, w.toXMLString().indexOf("<c>null</c>") >= 0);
		}
	}
}
