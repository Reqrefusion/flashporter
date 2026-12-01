package
{
	// A private method or getter of a class is not overridden by a subclass member of the same name
	// (PrivBase, PrivChild): each class's code reaches its own.
	public class T_PrivateMethod
	{
		public static function run():void
		{
			var c:PrivChild = new PrivChild();
			trace(c.useIt(), c.sizeIs());
			trace(c.measure(), c.size);
			var p:PrivBase = c;
			trace(p.useIt(), p.sizeIs());
			var d:* = c;
			trace(d.measure(), d.size);
			trace(new PrivBase().useIt());
		}
	}
}
