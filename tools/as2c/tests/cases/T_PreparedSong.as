package
{
	import flash.utils.ByteArray;

	// a module whose song was made ready on the PC (run_tests.py writes the file of "a ready song") is played from its
	// file; any other is computed by the game's player
	public class T_PreparedSong
	{
		private static function play(text:String, listen:Boolean):void
		{
			var m:ModPlayer = new ModPlayer();
			var b:ByteArray = new ByteArray();
			b.writeUTFBytes(text);
			if (listen)
				m.onProgress = function(percent:int):void { trace("progress", percent); };
			m.playBytes(b);
			trace(text, m.computed, m.stopnow, b.length, m.wave == null);
		}

		public static function run():void
		{
			play("a ready song", true);
			play("a ready song", false);
			play("a ready song.", true);
			play("", false);
		}
	}
}
