package
{
	// helper class of T_Classes
	public class Dog extends Animal
	{
		public var tricks:Array = [];

		public function Dog(name:String)
		{
			super(name);
			tricks.push("sit");
		}

		override public function speak():String
		{
			return name + " woof";
		}

		public function superSpeak():String
		{
			return super.speak();
		}
	}
}
