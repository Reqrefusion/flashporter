// Declarations only (tools/as2c/lib_native): the engine's sound backend (flash/sound_backend.h).
package flash.media
{
	import flash.utils.ByteArray;

	public class SoundBackend
	{
		public static function load(embedName:String):int { return -1; }
		public static function exists(embedName:String):Boolean { return false; }
		public static function fromBytes(b:ByteArray, at:uint, bytes:uint, bits:int, channels:int, rate:int):int { return -1; }
		public static function prepared(b:ByteArray):int { return -1; }
		public static function length(sound:int):Number { return 0; }
		public static function play(sound:int, startTimeMs:Number, loops:int, volume:Number, pan:Number):int { return -1; }
		public static function stop(voice:int):void {}
		public static function setTransform(voice:int, volume:Number, pan:Number):void {}
		public static function position(voice:int):Number { return 0; }
		public static function finished(voice:int):Boolean { return true; }
		public static function setMasterVolume(volume:Number):void {}
	}
}
