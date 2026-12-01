package
{
	public dynamic class DefinitionError extends Error
	{
		public function DefinitionError(message:String = "", id:int = 0)
		{
			super(message, id);
			name = "DefinitionError";
		}
	}
}
