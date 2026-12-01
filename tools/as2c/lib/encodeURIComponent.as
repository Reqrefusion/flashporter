package
{
	public function encodeURIComponent(uri:String):String
	{
		return URICodec.encode(uri, "-_.!~*'()");
	}
}
