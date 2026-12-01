package flash.media
{
	public final class SoundTransform
	{
		public var volume:Number;
		public var pan:Number;
		public var leftToLeft:Number = 1;
		public var leftToRight:Number = 0;
		public var rightToLeft:Number = 0;
		public var rightToRight:Number = 1;

		public function SoundTransform(vol:Number = 1, panning:Number = 0)
		{
			volume = vol;
			pan = panning;
		}
	}
}
