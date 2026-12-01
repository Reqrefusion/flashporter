package
{
	// Getters and setters are virtual (AVM2): a property read or written through the parent's type
	// runs the child's override; super.v inside it runs the parent's; an interface getter runs the
	// implementing class's.
	public class T_VirtualProps
	{
		public static function run():void
		{
			var b:VPBase = new VPChild();
			trace(b.v);
			b.v = 3;
			trace(b.log);
			var base:VPBase = new VPBase();
			base.v = 4;
			trace(base.v, base.log);
			var i:IVP = new VPImpl();
			trace(i.n);
		}
	}
}
