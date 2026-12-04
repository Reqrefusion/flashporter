// The sounds a SWF made by the program starts in its first frame (Loader.loadBytes). Before Flash Player 10 a program
// played samples it had computed by writing a SWF around them: DefineSound + StartSound (Level Up!'s MOD player,
// DynSound of the Haxe modplayer). ADAPTATION: plain samples only (formats 0 and 3; not ADPCM, MP3...), no envelope,
// no in / out point; DefineSound and StartSound tags before the first ShowFrame.
package flash.media
{
	import flash.utils.ByteArray;

	public class SwfSound
	{
		private var _id:int;
		private var _loops:int;

		public function SwfSound(id:int, loops:int)
		{
			_id = id;
			_loops = loops;
		}

		public function start():void
		{
			var t:SoundTransform = new SoundTransform();
			var voice:int = SoundBackend.play(_id, 0, _loops, SoundMixer.soundTransform.volume, 0);
			if (voice >= 0)
				SoundChannel.start(voice, t);
		}

		// a module whose song port.py made ready (tools/as2c/players.py): played, true
		public static function prepared(b:ByteArray, again:Boolean):Boolean
		{
			var id:int = SoundBackend.prepared(b);
			if (id < 0)
				return false;
			new SwfSound(id, again ? 65534 : 0).start();
			return true;
		}

		public function toString():String
		{
			return "sound of " + int(SoundBackend.length(_id) + 0.5) + " ms, again " + _loops;
		}

		private static function u16(b:ByteArray, at:uint):uint
		{
			return b[at] | (b[at + 1] << 8);
		}

		private static function u32(b:ByteArray, at:uint):uint
		{
			return uint(b[at] | (b[at + 1] << 8) | (b[at + 2] << 16) | (b[at + 3] << 24));
		}

		// the sounds to start (empty: none), their samples copied. Read by place: the array's position stays
		public static function read(b:ByteArray):Array
		{
			var found:Array = [];
			if (b == null || b.length < 21 || b[1] != 0x57 || b[2] != 0x53 || (b[0] != 0x46 && b[0] != 0x43))
				return found; // not FWS, CWS
			if (b[0] == 0x43) {
				var body:ByteArray = new ByteArray();
				body.writeBytes(b, 8);
				try {
					body.uncompress();
				} catch (e:Error) {
					return found;
				}
				return tags(body, 0, found);
			}
			return tags(b, 8, found);
		}

		private static function tags(b:ByteArray, at:uint, found:Array):Array
		{
			if (b.length < at + 9)
				return found;
			at += uint((5 + 4 * (b[at] >> 3) + 7) / 8) + 4; // the size (RECT), the frame rate and count
			var defined:Object = {}; // the sound's number -> where its tag is
			while (at + 2 <= b.length) {
				var head:uint = u16(b, at);
				var tag:uint = head >> 6, size:uint = head & 63;
				at += 2;
				if (size == 63) {
					if (at + 4 > b.length)
						break;
					size = u32(b, at);
					at += 4;
				}
				if (tag == 0 || tag == 1 || size > b.length - at)
					break; // End, ShowFrame, or not a SWF's tag
				if (tag == 14 && size >= 7)
					defined[u16(b, at)] = [at, size];
				if (tag == 15 && size >= 3 && defined[u16(b, at)] != undefined) {
					var info:uint = b[at + 2], loops:uint = 1, p:uint = at + 3;
					p += (info & 1 ? 4 : 0) + (info & 2 ? 4 : 0);
					if ((info & 4) != 0 && p + 2 <= at + size)
						loops = u16(b, p);
					var where:Array = defined[u16(b, at)];
					var id:int = (info & 32) != 0 ? -1 : make(b, where[0], where[1]); // 32: it stops the sound
					if (id >= 0)
						found.push(new SwfSound(id, loops > 1 ? loops - 1 : 0));
				}
				at += size;
			}
			return found;
		}

		// DefineSound: number (2), format (4 bits) rate (2) 16 bit (1) stereo (1), samples (4), the data
		private static function make(b:ByteArray, at:uint, size:uint):int
		{
			var how:uint = b[at + 2], format:uint = how >> 4;
			if (format != 0 && format != 3)
				return -1;
			var bits:int = (how & 2) != 0 ? 16 : 8, channels:int = (how & 1) + 1;
			var rate:int = [5512, 11025, 22050, 44100][(how >> 2) & 3];
			var bytes:Number = Math.min(size - 7, Number(u32(b, at + 3)) * channels * bits / 8);
			return SoundBackend.fromBytes(b, at + 7, uint(bytes), bits, channels, rate);
		}
	}
}
