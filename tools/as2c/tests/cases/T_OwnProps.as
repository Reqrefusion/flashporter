package
{
	// Object's own methods called without `this.` inside a class (Anodyne's FlxSprite:
	// if (hasOwnProperty("player")) ...): a property of a dynamic subclass counts, a declared one too.
	public dynamic class T_OwnProps
	{
		public var declared:int = 1;

		public function check():void
		{
			trace(hasOwnProperty("declared"), hasOwnProperty("missing"));
			this["extra"] = 5;
			trace(hasOwnProperty("extra"));
		}

		public static function run():void
		{
			new T_OwnProps().check();
		}
	}
}
