package
{
	public dynamic class SecurityError extends Error
	{
		public function SecurityError(message:String = "", id:int = 0)
		{
			super(message, id);
			name = "SecurityError";
		}
	}
}
