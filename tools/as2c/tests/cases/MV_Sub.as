package
{
	import flash.events.Event;

	// T_MethodValue: overrides the method its parent passes as a value
	public class MV_Sub extends MV_Base
	{
		override protected function onGo(e:Event):void
		{
			super.onGo(e);
			log.push("sub");
		}

		override public function hello():String
		{
			return "sub hello";
		}

		public function superValue():Function
		{
			return super.hello;
		}
	}
}
