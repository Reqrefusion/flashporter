package
{
	public class MyError extends Error
	{
		public var code:int = 3;

		public function MyError(message:String)
		{
			super(message);
			name = "MyError";
		}
	}
}
