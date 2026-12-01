// flash.media.SoundMixer: the global volume and stopAll over the channels of flash.media.SoundChannel.
package flash.media
{
	public final class SoundMixer
	{
		private static var _transform:SoundTransform = new SoundTransform();
		public static var bufferTime:int = 1000;
		public static var audioPlaybackMode:String = "media";
		public static var useSpeakerphoneForVoice:Boolean = false;

		public static function get soundTransform():SoundTransform
		{
			return _transform;
		}

		public static function set soundTransform(t:SoundTransform):void
		{
			_transform = new SoundTransform(t.volume, t.pan);
			SoundChannel.applyMaster();
		}

		public static function stopAll():void
		{
			SoundChannel.stopAll();
		}

		public static function areSoundsInaccessible():Boolean
		{
			return false;
		}

		public static function computeSpectrum(outputArray:Object, FFTMode:Boolean = false, stretchFactor:int = 0):void
		{
		}
	}
}
