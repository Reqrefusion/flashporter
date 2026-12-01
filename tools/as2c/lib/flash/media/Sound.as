// flash.media.Sound written in AS3: an embedded sound ([Embed] mp3 / wav: `new SndClass()` gives a
// Sound through loadEmbedded, as3rt.c Embed_object) or a file of the game's data loaded by URL;
// playing goes to the engine's backend (SoundBackend). ADAPTATION: no streaming from the network
// (a URL outside the game's files dispatches IOErrorEvent.IO_ERROR, Flash's answer offline);
// extract / id3 give nothing.
// ADAPTATION, dynamic sound: a Sound without data of its own that has a SampleDataEvent.SAMPLE_DATA
// listener (Anodyne's FlxSound: seamless looping music) is asked for samples once when it is played;
// the embedded sound its listener reads with extract() is then played instead, looped. The loop point
// the listener would choose is not kept.
package flash.media
{
	import flash.events.Event;
	import flash.events.EventDispatcher;
	import flash.events.IOErrorEvent;
	import flash.events.SampleDataEvent;
	import flash.utils.ByteArray;
	import flash.net.URLRequest;
	import flash.utils.TimerQueue;

	public class Sound extends EventDispatcher
	{
		private var _id:int = -1;
		public var url:String;
		public var isBuffering:Boolean = false;
		public var isURLInaccessible:Boolean = false;
		public var id3:Object = {};

		public function Sound(stream:URLRequest = null, context:SoundLoaderContext = null)
		{
			super();
			if (stream != null)
				load(stream, context);
		}

		// the embedded file: as3rt.c Embed_object for an [Embed] of a sound
		public function loadEmbedded(embedName:String):void
		{
			url = embedName;
			_id = SoundBackend.load(embedName);
		}

		public function load(stream:URLRequest, context:SoundLoaderContext = null):void
		{
			url = stream.url;
			// a missing file: IO_ERROR and no sound (audit EKT-06; the backends keep a silent one)
			_id = SoundBackend.exists(stream.url) ? SoundBackend.load(stream.url) : -1;
			var self:Sound = this;
			TimerQueue.add(function():void {
				if (self._id >= 0)
					self.dispatchEvent(new Event(Event.COMPLETE));
				else
					self.dispatchEvent(new IOErrorEvent(IOErrorEvent.IO_ERROR, false, false, "Error #2032: Stream Error. URL: " + self.url, 2032));
			}, 0, [], false);
		}

		public function get length():Number
		{
			return SoundBackend.length(_id);
		}

		public function get bytesLoaded():uint { return _id >= 0 ? 1 : 0; }
		public function get bytesTotal():int { return _id >= 0 ? 1 : 0; }

		// the sound a SAMPLE_DATA listener read last (extract)
		private static var extracted:Sound;

		public function play(startTime:Number = 0, loops:int = 0, sndTransform:SoundTransform = null):SoundChannel
		{
			if (_id < 0 && hasEventListener(SampleDataEvent.SAMPLE_DATA)) {
				extracted = null;
				dispatchEvent(new SampleDataEvent(SampleDataEvent.SAMPLE_DATA, false, false, 0, new ByteArray()));
				var source:Sound = extracted;
				extracted = null;
				if (source == null || source._id < 0)
					return null;
				return source.play(0, 0x7fffffff, sndTransform);
			}
			if (_id < 0)
				return null;
			var t:SoundTransform = sndTransform != null ? sndTransform : new SoundTransform();
			var voice:int = SoundBackend.play(_id, startTime, loops, t.volume * SoundMixer.soundTransform.volume, t.pan);
			if (voice < 0)
				return null; // Flash: null when the sound card has no free channel
			return SoundChannel.start(voice, t);
		}

		public function close():void {}
		public function extract(target:Object, length:Number, startPosition:Number = -1):Number
		{
			extracted = this;
			return 0;
		}
	}
}
