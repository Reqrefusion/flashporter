// flash.ui.ContextMenu: the right-click menu. The console has no right click: a menu is built and
// kept, never shown, its events never sent.
package flash.ui
{
	import flash.events.EventDispatcher;

	public final class ContextMenu extends EventDispatcher
	{
		public var customItems:Array = [];
		public var builtInItems:ContextMenuBuiltInItems = new ContextMenuBuiltInItems();
		public var items:Array = [];

		public function ContextMenu()
		{
			super();
		}

		public static function get isSupported():Boolean { return false; }

		public function hideBuiltInItems():void
		{
			builtInItems.forwardAndBack = builtInItems.loop = builtInItems.play = builtInItems.print = false;
			builtInItems.quality = builtInItems.rewind = builtInItems.save = builtInItems.zoom = false;
		}

		public function clone():ContextMenu
		{
			var c:ContextMenu = new ContextMenu();
			c.customItems = customItems.slice();
			return c;
		}
	}
}
