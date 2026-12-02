package
{
	// E4X equality with a value that is not XML (ECMA-357 11.5.1): XML or a one-item XMLList with simple
	// content compares as its string, ToString(x) == ToString(y). Snailiad's save (SaveData.isVarTrue:
	// xml.vars.child(name) == true) read every flag back as false: a weapon picked up was gone after the
	// game was started again (2026-12-02).
	public class T_XmlEqualsBool
	{
		public static function run():void
		{
			var x:XML = <SaveData><vars><hasWeaponOne>true</hasWeaponOne><no>false</no><n>5</n><s>hi</s></vars></SaveData>;
			trace(x.vars.hasWeaponOne == true);
			trace(x.vars.child("hasWeaponOne") == true);
			trace(true == x.vars.child("hasWeaponOne"));
			trace(x.vars.hasWeaponOne != true);
			trace(x.vars.no == false);
			trace(x.vars.no == true);
			trace(x.vars.hasWeaponOne == "true");
			trace(x.vars.n == 5);
			trace(x.vars.s == "hi");
			trace(x.vars.missing == true);
			var name:String = "hasWeaponOne";
			trace(Boolean(x.vars.child(name).length()) && x.vars.child(name) == true);
			// after a save and a load (the XML as text and back)
			var y:XML = new XML(x.toString());
			trace(Boolean(y.vars.child(name).length()) && y.vars.child(name) == true);
			var one:XML = y.vars.hasWeaponOne[0];
			trace(one == true, one == "true");
		}
	}
}
