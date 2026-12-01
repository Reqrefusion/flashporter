// flash.external.ExtensionContext (Adobe AIR native extensions, .ane): AIR returns null from
// createExtensionContext when the extension is not packaged for the device; the console has none.
package flash.external
{
	import flash.events.EventDispatcher;

	public class ExtensionContext extends EventDispatcher
	{
		public var actionScriptData:Object;

		public function ExtensionContext()
		{
			super();
		}

		public static function createExtensionContext(extensionID:String, contextType:String):ExtensionContext
		{
			return null;
		}

		public static function getExtensionDirectory(extensionID:String):Object
		{
			return null;
		}

		public function call(functionName:String, ...args):Object { return null; }
		public function dispose():void {}
	}
}
