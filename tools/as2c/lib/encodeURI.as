package
{
	public function encodeURI(uri:String):String
	{
		return URICodec.encode(uri, "-_.!~*'();/?:@&=+$,#");
	}
}
