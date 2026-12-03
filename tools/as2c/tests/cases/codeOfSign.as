package
{
	// as DragonBones' checkBytesTailisXML.as: a function, and the file's own code that fills what it reads
	public function codeOfSign(sign:String):int
	{
		return signCodes[sign];
	}
}

const signCodes:Object = new Object();
for each (var sign:String in "<>!".split(""))
{
	signCodes[sign] = sign.charCodeAt(0);
}
