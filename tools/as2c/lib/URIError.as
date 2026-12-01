package
{
	public dynamic class URIError extends Error
	{
		public function URIError(message:String = "", id:int = 0)
		{
			super(message, id);
			name = "URIError";
		}
	}
}
