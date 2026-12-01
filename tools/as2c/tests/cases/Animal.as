package
{
	// helper class of T_Classes
	public class Animal
	{
		public static var created:int = 0;
		public static const LEGS:int = 4;
		public var name:String;
		public var weight:Number = 3; // only reached by a name in a string (T_Classes: Helper.setProp)
		protected var _age:int = 1;

		public function Animal(name:String = "animal")
		{
			this.name = name;
			created++;
		}

		public function speak():String
		{
			return name + " ...";
		}

		public function describe():String
		{
			return "[" + speak() + "]";
		}

		public function get age():int
		{
			return _age;
		}

		public function set age(v:int):void
		{
			_age = v < 0 ? 0 : v;
		}

		public function legs(n:int = LEGS):int
		{
			return n;
		}
	}
}
