package flash.geom
{
	public class PerspectiveProjection
	{
		public var fieldOfView:Number = 55;
		public var projectionCenter:Point = new Point(250, 200);

		public function PerspectiveProjection()
		{
		}

		public function get focalLength():Number
		{
			return 250 / Math.tan(fieldOfView * Math.PI / 360);
		}

		public function set focalLength(value:Number):void
		{
			fieldOfView = Math.atan(250 / value) * 360 / Math.PI;
		}

		public function toMatrix3D():Matrix3D
		{
			var m:Matrix3D = new Matrix3D();
			var raw:Vector.<Number> = m.rawData;
			var f:Number = focalLength;
			raw[0] = f;
			raw[5] = f;
			raw[11] = 1;
			raw[15] = 0;
			m.rawData = raw;
			return m;
		}
	}
}
