package
{
	import flash.geom.Point;
	import flash.geom.Rectangle;

	// `is` and `as` of an untyped value that is a class, a Point or a Rectangle (Fear Less!: TweenMax.to(TooltipBtn, ...)
	// asks `target is TweenCore`): read as an object, its first bytes were taken for its class
	public class T_IsClassValue
	{
		public static var OY:Number = 3;

		public static function run():void
		{
			var all:Array = [T_IsClassValue, new Point(1.5, 2), new Rectangle(1e300, 2, 3, 4), new Box(1), "text", 5, true, null, undefined, [1], {a: 1}];
			for (var i:int = 0; i < all.length; i++)
			{
				var v:* = all[i];
				trace(i, v is Box, v is Array, v is Function, v is IVP, (v as Box) != null, (v as IVP) != null);
			}
			try
			{
				throw T_IsClassValue;
			}
			catch (e:Error)
			{
				trace("an Error");
			}
			catch (o:*)
			{
				trace("thrown class", o == T_IsClassValue);
			}
		}
	}
}
