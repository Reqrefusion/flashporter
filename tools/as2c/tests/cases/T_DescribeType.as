package
{
	import flash.utils.describeType;

	// Anodyne's DH.init_dialogue_state: the static variables of a data class, found with
	// describeType(Class)..variable and read with Class[name]. Flash lists the variables in no fixed
	// order: they are sorted here before printing.
	public class T_DescribeType
	{
		public static function run():void
		{
			var varList:XMLList = describeType(DT_Data)..variable;
			trace("variables", varList.length());
			var names:Array = [];
			var dialogue:Object = {};
			var state:Object = {};
			for (var i:int = 0; i < varList.length(); i++) {
				names.push(varList[i].@name.toXMLString());
				if (varList[i].@name.toXMLString().indexOf("_state") == -1)
					dialogue[varList[i].@name] = DT_Data[varList[i].@name];
				else
					state[varList[i].@name.toXMLString().split("_state")[0]] = DT_Data[varList[i].@name];
			}
			names.sort();
			trace(names.join(","));
			trace(dialogue["misc"]["any"]["title"].dialogue[0] + " C " + dialogue["misc"]["any"]["title"].dialogue[1]);
			trace(dialogue["bob"]["any"]["hello"].dialogue[0]);
			trace(state["misc"]["any"].seen);
		}
	}
}
