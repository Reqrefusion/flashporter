package
{
	// T_PrivateByName: the code of a superclass, reaching members by name (Anodyne's FlxSprite.destroy)
	public class PB_Base
	{
		public function clearByName():void
		{
			if (hasOwnProperty("parent"))
				this["parent"] = null;
		}

		public function readByName(name:String):*
		{
			return this[name];
		}
	}
}
