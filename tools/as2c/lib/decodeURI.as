package
{
	public function decodeURI(uri:String):String
	{
		return URICodec.decode(uri, ";/?:@&=+$,#");
	}
}
