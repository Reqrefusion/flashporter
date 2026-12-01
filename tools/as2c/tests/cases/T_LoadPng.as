package
{
	import flash.display.BitmapData;
	import flash.display.Loader;
	import flash.utils.ByteArray;

	// Loader.loadBytes of a PNG gives a Bitmap of its pixels (2026-11-22: it gave an empty MovieClip).
	// Loader.decodePng on PNG files of several kinds written by PIL (tools: make_png_test.py in the
	// session notes); the expected pixels are PIL's. Written by a script: do not edit by hand.
	public class T_LoadPng
	{
		private static function check(name:String, bytes:Array, w:int, h:int, want:Array):void
		{
			var b:ByteArray = new ByteArray();
			for each (var v:int in bytes)
				b.writeByte(v);
			var bd:BitmapData = Loader.decodePng(b);
			if (bd == null) {
				trace(name, "not decoded");
				return;
			}
			if (bd.width != w || bd.height != h) {
				trace(name, "size", bd.width, bd.height);
				return;
			}
			for (var i:int = 0; i < want.length; i++) {
				var got:uint = bd.getPixel32(i % w, int(i / w));
				var exp:uint = want[i];
				if ((exp >>> 24) == 0)
					exp = 0; // a transparent pixel reads back as 0 (Flash)
				if (got != exp) {
					trace(name, "pixel", i, got.toString(16), exp.toString(16));
					return;
				}
			}
			trace(name, "ok");
		}

		public static function run():void
		{
			check('rgba8', [137, 80, 78, 71, 13, 10, 26, 10, 0, 0, 0, 13, 73, 72, 68, 82, 0, 0, 0, 5, 0, 0, 0, 4, 8, 6, 0, 0, 0, 70, 51, 245, 64, 0, 0, 0, 41, 73, 68, 65, 84, 120, 218, 99, 100, 96, 96, 248, 111, 196, 192, 112, 3, 25, 179, 48, 216, 48, 48, 48, 48, 8, 162, 96, 36, 65, 37, 56, 70, 19, 52, 102, 96, 96, 48, 102, 0, 0, 177, 254, 7, 61, 44, 183, 87, 245, 0, 0, 0, 0, 73, 69, 78, 68, 174, 66, 96, 130], 5, 4, [0xFF000000, 0xD7320000, 0xAF640000, 0x87960000, 0x5FC80000, 0xFF003C00, 0xD7323C11, 0xAF643C22, 0x87963C33, 0x5FC83C44, 0xFF007800, 0xD7327822, 0xAF647844, 0x87967866, 0x5FC87888, 0xFF00B400, 0xD732B433, 0xAF64B466, 0x8796B499, 0x5FC8B4CC]);
			check('rgb8', [137, 80, 78, 71, 13, 10, 26, 10, 0, 0, 0, 13, 73, 72, 68, 82, 0, 0, 0, 3, 0, 0, 0, 3, 8, 2, 0, 0, 0, 217, 74, 34, 232, 0, 0, 0, 25, 73, 68, 65, 84, 120, 156, 99, 100, 56, 225, 155, 194, 192, 144, 194, 192, 192, 194, 112, 142, 1, 2, 16, 44, 0, 70, 195, 3, 131, 4, 81, 27, 52, 0, 0, 0, 0, 73, 69, 78, 68, 174, 66, 96, 130], 3, 3, [0xFF00C84D, 0xFF64C84D, 0xFFC8C84D, 0xFF00964D, 0xFF64964D, 0xFFC8964D, 0xFF00644D, 0xFF64644D, 0xFFC8644D]);
			check('pal2', [137, 80, 78, 71, 13, 10, 26, 10, 0, 0, 0, 13, 73, 72, 68, 82, 0, 0, 0, 6, 0, 0, 0, 2, 2, 3, 0, 0, 0, 6, 51, 69, 205, 0, 0, 0, 12, 80, 76, 84, 69, 255, 0, 0, 0, 255, 0, 0, 0, 255, 10, 20, 30, 34, 136, 41, 4, 0, 0, 0, 2, 116, 82, 78, 83, 255, 0, 229, 183, 48, 74, 0, 0, 0, 14, 73, 68, 65, 84, 120, 156, 99, 148, 254, 202, 18, 248, 5, 0, 6, 9, 2, 91, 16, 80, 192, 160, 0, 0, 0, 0, 73, 69, 78, 68, 174, 66, 96, 130], 6, 2, [0xFFFF0000, 0x0000FF00, 0xFF0000FF, 0xFF0A141E, 0xFFFF0000, 0x0000FF00, 0x0000FF00, 0xFF0000FF, 0xFF0A141E, 0xFFFF0000, 0x0000FF00, 0xFF0000FF]);
			check('grey8', [137, 80, 78, 71, 13, 10, 26, 10, 0, 0, 0, 13, 73, 72, 68, 82, 0, 0, 0, 4, 0, 0, 0, 2, 8, 0, 0, 0, 0, 90, 195, 34, 191, 0, 0, 0, 18, 73, 68, 65, 84, 120, 156, 99, 100, 176, 177, 177, 97, 98, 103, 103, 103, 7, 0, 5, 80, 0, 212, 97, 89, 60, 206, 0, 0, 0, 0, 73, 69, 78, 68, 174, 66, 96, 130], 4, 2, [0xFF000000, 0xFF3C3C3C, 0xFF787878, 0xFFB4B4B4, 0xFF070707, 0xFF434343, 0xFF7F7F7F, 0xFFBBBBBB]);
			check('greyA', [137, 80, 78, 71, 13, 10, 26, 10, 0, 0, 0, 13, 73, 72, 68, 82, 0, 0, 0, 3, 0, 0, 0, 2, 8, 4, 0, 0, 0, 55, 125, 174, 145, 0, 0, 0, 22, 73, 68, 65, 84, 120, 156, 99, 96, 248, 31, 245, 127, 203, 127, 22, 134, 57, 12, 12, 12, 12, 0, 43, 74, 4, 172, 143, 42, 100, 9, 0, 0, 0, 0, 73, 69, 78, 68, 174, 66, 96, 130], 3, 2, [0xFF000000, 0xFF5A5A5A, 0xFFB4B4B4, 0x9B000000, 0x9B5A5A5A, 0x9BB4B4B4]);
			check('grey16', [137, 80, 78, 71, 13, 10, 26, 10, 0, 0, 0, 13, 73, 72, 68, 82, 0, 0, 0, 3, 0, 0, 0, 1, 16, 0, 0, 0, 0, 110, 27, 151, 43, 0, 0, 0, 15, 73, 68, 65, 84, 120, 156, 99, 96, 96, 40, 53, 120, 149, 0, 0, 4, 159, 1, 240, 212, 82, 147, 64, 0, 0, 0, 0, 73, 69, 78, 68, 174, 66, 96, 130], 3, 1, [0xFF000000, 0xFF757575, 0xFFEAEAEA]);
			var junk:ByteArray = new ByteArray();
			junk.writeUTFBytes("not a png at all, just text");
			trace(Loader.decodePng(junk) == null);
		}
	}
}
