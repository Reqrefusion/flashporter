// flash.net.navigateToURL: the console has no browser; the request is written to the log.
package flash.net
{
	public function navigateToURL(request:URLRequest, window:String = null):void
	{
		trace("navigateToURL: " + (request != null ? request.url : "null"));
	}
}
