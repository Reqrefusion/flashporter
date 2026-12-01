package
{
	public dynamic class EvalError extends Error
	{
		public function EvalError(message:String = "", id:int = 0)
		{
			super(message, id);
			name = "EvalError";
		}
	}
}
