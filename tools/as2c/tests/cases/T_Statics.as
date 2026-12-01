package
{
	// A class is initialised before its first use (AVM2). StaticsA's initialiser (run first by name
	// order) reads StaticsB's statics, which are computed at run time: B must be initialised then,
	// once, and a subclass initialises its parent first.
	public class T_Statics
	{
		public static function run():void
		{
			trace(StaticsA.a, StaticsA.list.length, StaticsB.b, StaticsB.runs);
			trace(StaticsC.c, StaticsC.fromParent);
			trace(StaticsB.twice(), StaticsB.runs);
		}
	}
}
