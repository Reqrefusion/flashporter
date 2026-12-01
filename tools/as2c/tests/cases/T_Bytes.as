package
{
	import flash.utils.ByteArray;

	// ByteArray.writeObject + readObject: the way AS3 games make a deep copy of an Object tree
	public class T_Bytes
	{
		public static function run():void
		{
			var o:Object = {a: [1, 2], b: {c: "d"}};
			var ba:ByteArray = new ByteArray();
			ba.writeObject(o);
			ba.position = 0;
			var copy:Object = ba.readObject();
			copy.a.push(3);
			copy.b.c = "e";
			trace(o.a, o.b.c, copy.a, copy.b.c);
		}
	}
}
