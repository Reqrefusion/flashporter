// ADAPTATION: the Kongregate API. A game on Kongregate loads http://www.kongregate.com/flash/API_AS3_Local.swf
// (Loader.load) and reads kongregate.services / .stats / .user from its content. The console has no
// network: Loader.load of that URL completes with this object instead of IOErrorEvent #2035, an API that
// is not connected (a guest; submits go nowhere). Without it Level Up! read undefined.services in its
// splash state (FlxKong.test) and stopped on a black screen for good (2026-11-21); offline Flash
// would stop there too, the game was only ever played online.
package flash.display
{
	public dynamic class KongregateOffline extends MovieClip
	{
		public var services:KongregateOfflinePart = new KongregateOfflinePart();
		public var user:KongregateOfflinePart = new KongregateOfflinePart();
		public var scores:KongregateOfflinePart = new KongregateOfflinePart();
		public var stats:KongregateOfflinePart = new KongregateOfflinePart();
		public var mtx:KongregateOfflinePart = new KongregateOfflinePart();
		public var sharedContent:KongregateOfflinePart = new KongregateOfflinePart();
		public var images:KongregateOfflinePart = new KongregateOfflinePart();

		public function KongregateOffline()
		{
			super();
		}

		public static function isApiUrl(url:String):Boolean
		{
			return url != null && url.toLowerCase().indexOf("kongregate.com/flash/api") >= 0;
		}
	}
}
