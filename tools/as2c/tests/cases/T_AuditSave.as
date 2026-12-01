package
{
	import flash.net.SharedObject;

	// A SharedObject keeps the public variables of an object of a class (audit AUD-041): Flash's AMF
	// writes them (it comes back as an Object with those properties, the class is not kept without
	// registerClassAlias). for...in does not list them, and the library wrote such an object as an
	// empty one. Private and static variables are not written.
	public class T_AuditSave
	{
		public static function run():void
		{
			var s:AuditSav = new AuditSav();
			s.hp = 7;
			var back:Object = SharedObject.decode(SharedObject.encode({p: s}), [0]);
			trace(back.p.hp, back.p.name, back.p.items, back.p.secret, back.p.count);
			var so:SharedObject = SharedObject.getLocal("as2c_audit_save");
			so.data.p = s;
			trace(so.flush());
		}
	}
}
