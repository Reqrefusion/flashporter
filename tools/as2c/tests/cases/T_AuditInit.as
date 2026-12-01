package
{
	// Object creation order (audit AUD-029, AUD-004, AUD-030). In AVM2 a field with a constant
	// initializer has that value as soon as the object exists (it is the slot's default), and a
	// class's other field initializers run when its constructor starts, BEFORE super() (T_PreSuper).
	// So AuditFB's y = x + 1 sees the parent's constant 1, not its constructor's 10 and not 0.
	// arguments.length is the number of arguments actually passed, also through new and super().
	// An uninitialized Object or Function is null; only * is undefined.
	public class T_AuditInit
	{
		public static var cb:Function;
		public static var obj:Object;
		public static var any:*;

		public static function run():void
		{
			var b:AuditFB = new AuditFB();
			trace(b.y, b.x, b.log);
			var b2:AuditFB = new AuditFB(1);
			trace(b2.log);
			var a:AuditFA = new AuditFA(1, 2);
			trace(a.log);

			var o:Object;
			var f:Function;
			var u:*;
			trace(o == null, o === null, o, f === null, f, u === undefined, u);
			trace(cb === null, obj === null, any === undefined);
			if (cb != null)
				cb();
			trace("no call");
		}
	}
}
