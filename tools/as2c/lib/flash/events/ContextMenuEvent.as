package flash.events
{
	import flash.display.InteractiveObject;

	public class ContextMenuEvent extends Event
	{
		public static const MENU_ITEM_SELECT:String = "menuItemSelect";
		public static const MENU_SELECT:String = "menuSelect";

		public var mouseTarget:InteractiveObject;
		public var contextMenuOwner:InteractiveObject;
		public var isMouseTargetInaccessible:Boolean = false;

		public function ContextMenuEvent(type:String, bubbles:Boolean = false, cancelable:Boolean = false, mouseTarget:InteractiveObject = null,
			contextMenuOwner:InteractiveObject = null)
		{
			super(type, bubbles, cancelable);
			this.mouseTarget = mouseTarget;
			this.contextMenuOwner = contextMenuOwner;
		}

		override public function clone():Event
		{
			return new ContextMenuEvent(type, bubbles, cancelable, mouseTarget, contextMenuOwner);
		}
	}
}
