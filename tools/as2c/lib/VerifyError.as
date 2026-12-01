package
{
	public dynamic class VerifyError extends Error
	{
		public function VerifyError(message:String = "", id:int = 0)
		{
			super(message, id);
			name = "VerifyError";
		}
	}
}
