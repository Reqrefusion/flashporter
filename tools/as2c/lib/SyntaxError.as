package
{
	public dynamic class SyntaxError extends Error
	{
		public function SyntaxError(message:String = "", id:int = 0)
		{
			super(message, id);
			name = "SyntaxError";
		}
	}
}
