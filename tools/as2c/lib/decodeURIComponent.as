package
{
	public function decodeURIComponent(uri:String):String
	{
		return URICodec.decode(uri, "");
	}
}
