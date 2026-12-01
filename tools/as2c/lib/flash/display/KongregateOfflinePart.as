// ADAPTATION: one service of the offline Kongregate API (KongregateOffline.as): a guest that is not
// connected; what the game sends is dropped.
package flash.display
{
	import flash.events.EventDispatcher;

	public dynamic class KongregateOfflinePart extends EventDispatcher
	{
		public function KongregateOfflinePart()
		{
			super();
		}

		public function connect(...args):Boolean { return true; }
		public function isGuest():Boolean { return true; }
		public function isConnected():Boolean { return false; }
		public function getUsername():String { return "Guest"; }
		public function getUserId():Number { return 0; }
		public function getGameAuthToken():String { return ""; }
		public function submit(...args):void {}
		public function submitArray(...args):void {}
		public function setMode(...args):void {}
		public function requestList(...args):void {}
		public function showSignInBox(...args):void {}
		public function showRegistrationBox(...args):void {}
	}
}
