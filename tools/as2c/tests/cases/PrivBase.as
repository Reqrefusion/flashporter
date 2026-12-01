package
{
	// T_PrivateMethod: a private method is the class's own; a subclass method of the same name is
	// another method, not an override (the library's DisplayObject.measure and Flex's UIComponent.measure:
	// as2c took it for one and called the child's with the parent's arguments, 2026-11-23)
	public class PrivBase
	{
		private function measure(a:Number, b:Number):Number
		{
			return a * 10 + b;
		}

		public function useIt():Number
		{
			return measure(4, 2);
		}

		private function get size():int
		{
			return 7;
		}

		public function sizeIs():int
		{
			return size;
		}
	}
}
