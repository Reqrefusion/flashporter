package
{
	import package1.*;

	// from Jangaroo's compiler tests (CoreMedia, Apache License 2.0)
	public class T_JooMethodCall
	{
		public static function run():void
		{
			var obj:TestMethodCall = new TestMethodCall();
			var t:TestMethodCall = new TestMethodCall();
			trace("0", TestMethodCall.s(43));
			trace("1", obj.m(43));
			trace("2", obj.callm(43, t));
			trace("3", obj.callmViaThis(43, t));
			trace("4", obj.callmViaObject(43, t));
			trace("5", obj.callmViaVar(43, t));
			trace("6", obj.callmViaField(43, t));
			trace("7", obj.callmViaThisDotField(43, t));
			trace("8", obj.callProt(43, t));
			trace("9", obj.callProtViaThis(43, t));
			trace("10", obj.callProtViaObject(43, t));
			trace("11", obj.callProtViaVar(43, t));
			trace("12", obj.callProtViaField(43, t));
			trace("13", obj.callProtViaThisDotField(43, t));
			trace("14", obj.callPriv(43, t));
			trace("15", obj.callPrivViaThis(43, t));
			trace("16", obj.callPrivViaObject(43, t));
			trace("17", obj.callPrivViaVar(43, t));
			trace("18", obj.callPrivViaField(43, t));
			trace("19", obj.callPrivViaThisDotField(43, t));
		}
	}
}
