package
{
	import flash.display.Loader;
	import flash.events.Event;
	import flash.events.SampleDataEvent;
	import flash.media.Sound;
	import flash.media.SoundBackend;
	import flash.media.SoundChannel;
	import flash.media.SwfSound;
	import flash.utils.ByteArray;

	// sounds the program makes: a SWF around samples (Level Up!'s MOD player: DefineSound + StartSound, its music was
	// silent), loadPCMFromByteArray, a SAMPLE_DATA listener that ends; and an untyped ByteArray's [i] (2026-12-04)
	public class T_MadeSound
	{
		private static function tag(b:ByteArray, code:int, size:int):void
		{
			if (size >= 63) {
				b.writeShort(code << 6 | 0x3F);
				b.writeInt(size);
			} else {
				b.writeShort(code << 6 | size);
			}
		}

		// how: DefineSound's byte; info: StartSound's bytes
		private static function swf(samples:ByteArray, count:uint, how:int, info:Array, packed:Boolean = false):ByteArray
		{
			var b:ByteArray = new ByteArray(), body:ByteArray = new ByteArray();
			b.endian = body.endian = "littleEndian";
			for each (var v:int in [0x78, 0, 5, 0x5F, 0, 0, 0x0F, 0xA0, 0, 0, 12, 1, 0])
				body.writeByte(v);
			tag(body, 9, 3); // the background's colour: passed over
			body.writeByte(1), body.writeByte(2), body.writeByte(3);
			tag(body, 14, 7 + samples.length);
			body.writeShort(1);
			body.writeByte(how);
			body.writeUnsignedInt(count);
			body.writeBytes(samples);
			tag(body, 15, 2 + info.length);
			body.writeShort(1);
			for each (v in info)
				body.writeByte(v);
			tag(body, 0, 0);
			b.writeUTFBytes(packed ? "CWS" : "FWS");
			b.writeByte(7);
			b.writeUnsignedInt(8 + body.length);
			if (packed)
				body.compress();
			b.writeBytes(body);
			return b;
		}

		private static function show(name:String, b:ByteArray):void
		{
			var at:uint = b.position;
			var s:Array = SwfSound.read(b);
			trace(name, s.length, s.length > 0 ? s[0] : "-", b.position == at);
		}

		public static function run():void
		{
			var pcm:ByteArray = new ByteArray();
			pcm.length = 44100; // 22050 samples of 16 bits
			show("16 bit", swf(pcm, 22050, 62, [0]));
			show("loops", swf(pcm, 22050, 62, [4, 3, 0]));
			show("for ever", swf(pcm, 22050, 62, [4, 255, 255]));
			show("8 bit stereo 11025", swf(pcm, 22050, 0x35, [0]));
			show("count too large", swf(pcm, 999999, 62, [0]));
			show("packed", swf(pcm, 22050, 62, [0], true));
			show("mp3", swf(pcm, 22050, 46, [0]));
			show("stopped", swf(pcm, 22050, 62, [32]));
			show("not a swf", pcm);
			var cut:ByteArray = swf(pcm, 22050, 62, [0]);
			cut.length = 1000;
			show("cut", cut);

			var b:* = new ByteArray();
			b.length = 4;
			b[2] = 300;
			b[6] = -1;
			var i:Number = 2;
			trace(b[i], b[6], b[0], b.length, b["2"]);
			b.length = 3000000;
			b[2999999] = 7;
			trace(b[2999999], b.length);
			b.length = 0;
			trace(b.length, b.position);
			b.writeByte(5);
			trace(b[0], b.length);

			var s:Sound = new Sound();
			var f:ByteArray = new ByteArray();
			for (var k:int = 0; k < 4410; k++)
				f.writeFloat(k % 3 - 1);
			f.position = 0;
			s.loadPCMFromByteArray(f, 4410, "float", false);
			trace("pcm", s.length, s.play() != null, s.play() != null);

			var made:Sound = new Sound(), asked:Array = [];
			made.addEventListener(SampleDataEvent.SAMPLE_DATA, function(e:SampleDataEvent):void {
				asked.push(e.position);
				for (var n:int = 0; n < (asked.length < 3 ? 4096 : 100) * 2; n++)
					e.data.writeFloat(0.5);
			});
			trace("sampled", made.play() != null, asked);
			var endless:Sound = new Sound();
			endless.addEventListener(SampleDataEvent.SAMPLE_DATA, function(e:SampleDataEvent):void {
				for (var n:int = 0; n < 8192 * 2; n++)
					e.data.writeFloat(0);
			});
			trace("endless", endless.play());
		}
	}
}
