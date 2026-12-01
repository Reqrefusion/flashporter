// flash.events.SampleDataEvent: a Sound without data of its own asks its listener for samples.
// See flash.media.Sound.play for how the engine plays such a sound (ADAPTATION).
package flash.events
{
	import flash.utils.ByteArray;

	public class SampleDataEvent extends Event
	{
		public static const SAMPLE_DATA:String = "sampleData";

		public var position:Number;
		public var data:ByteArray;

		public function SampleDataEvent(type:String, bubbles:Boolean = false, cancelable:Boolean = false, theposition:Number = 0, thedata:ByteArray = null)
		{
			super(type, bubbles, cancelable);
			position = theposition;
			data = thedata;
		}

		override public function clone():Event
		{
			return new SampleDataEvent(type, bubbles, cancelable, position, data);
		}
	}
}
