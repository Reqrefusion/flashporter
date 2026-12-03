package
{
	public class T_FileLevel
	{
		public static function run():void
		{
			trace("the file's own code", codeOfSign("<"), codeOfSign(">"), codeOfSign("!"));
			trace("a class in a block", new FileLevelHelper(3).twice());
		}

		[Note(1)]
		public function noted():void
		{
		}
	}
}

// as Starling 1.x's AGALMiniAssembler.as
{
	class FileLevelHelper
	{
		private var n:int;

		public function FileLevelHelper(n:int)
		{
			this.n = n;
		}

		public function twice():int
		{
			return n * 2;
		}
	}
}
