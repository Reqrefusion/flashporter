package
{
	import flash.utils.ByteArray;

	// 2026-12-04: an embedded file and an XML text asked for again and again (as3rt.h AS3_AGAIN): from the second time on kept
	// copies are used. The program must not see it: what it does to one is not in the next
	public class T_SameAgain
	{
		[Embed(source = "pics/again.xml", mimeType = "application/octet-stream")] private static var File:Class;

		private static function get data():XML
		{
			var b:ByteArray = new File();
			return new XML(b.readUTFBytes(b.length));
		}

		public static function run():void
		{
			var i:int, x:XML, b:ByteArray, size:uint = 0;
			for (i = 0; i < 5; i++)
			{
				x = data;
				trace(i, x.@kind, x.layer[0].toString().length, x.objects.o.length(), x.objects.o[0].@x, x.objects.o[1], x.objects.o[1].parent().name());
				x.@kind = "changed";
				x.objects.o[0].@x = "99";
				x.objects[0].appendChild(<o id="3"/>);
				delete x.layer[0];
			}
			for (i = 0; i < 5; i++)
			{
				b = new File();
				size = i == 0 ? b.length : size;
				trace(i, b.length == size, b.position, b[0], b[b.length - 1]);
				b[0] = 65 + i;
				b.position = b.length;
				b.writeUTFBytes("more");
			}
			// another text of the same length, and one that differs in one character only
			b = new File();
			var text:String = b.readUTFBytes(b.length);
			trace(new XML(text).@kind, new XML(text).@kind, new XML(text).@kind);
			for (i = 0; i < 3; i++)
			{
				trace(new XML(text.split("in &amp; out").join("IN &amp; OUT")).objects.o[1], new XML(text).objects.o[1], new XML(text.split("map").join("MAP")).@kind);
			}
		}
	}
}
