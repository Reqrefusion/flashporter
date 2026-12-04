package
{
	import flash.utils.ByteArray;

	// the shape of the Haxe modplayer (tools/as2c/players.py knows it by these members): T_PreparedSong
	public class ModPlayer
	{
		public var wave:ByteArray;
		public var repeating:Boolean = true;
		public var stopnow:Boolean = true;
		public var onProgress:* = null;
		public var computed:int = 0;

		public function playBytes(song:ByteArray):void
		{
			stopnow = false;
			parseData(song);
			genWaveform(beginPlayback);
		}

		public function parseData(song:ByteArray):void
		{
			computed = song.length;
		}

		public function genWaveform(then:Function):void
		{
			wave = new ByteArray();
			while (calcSegment())
			{
			}
			then();
		}

		public function calcSegment():Boolean
		{
			wave.writeShort(0);
			return wave.length < 10;
		}

		public function beginPlayback():void
		{
			trace("plays", wave.length);
		}
	}
}
