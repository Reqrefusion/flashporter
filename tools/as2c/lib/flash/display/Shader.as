// flash.display.Shader: a Pixel Bender program. ADAPTATION: there is no Pixel Bender on the console:
// the byte code is kept, `data` holds the inputs and parameters the program sets, and nothing runs it
// (ShaderFilter leaves the picture as it is, ShaderJob does nothing).
package flash.display
{
	import flash.utils.ByteArray;

	public class Shader
	{
		public var data:ShaderData;
		public var precisionHint:String = "full";
		private var _byteCode:ByteArray;

		public function Shader(code:ByteArray = null)
		{
			data = new ShaderData(code);
			_byteCode = code;
		}

		public function set byteCode(code:ByteArray):void
		{
			_byteCode = code;
			data = new ShaderData(code);
		}
	}
}
