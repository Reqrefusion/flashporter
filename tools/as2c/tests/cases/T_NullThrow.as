package
{
	// Flash: a member of null or undefined (read, write, call) throws TypeError #1009, which a try catches
	// (and the event dispatch catches when nobody else does: Flash Player goes on)
	public class T_NullThrow
	{
		public static function run():void
		{
			var o:Object = null;
			var u:*;
			try { trace(o.x); } catch (e:TypeError) { trace("read", e.errorID); }
			try { o.x = 1; } catch (e2:TypeError) { trace("write", e2.errorID); }
			try { u.f(); } catch (e3:Error) { trace("call", e3.errorID, e3 is TypeError); }
			trace("after");
		}
	}
}
