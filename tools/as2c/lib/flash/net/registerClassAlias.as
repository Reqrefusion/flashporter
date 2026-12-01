// flash.net.registerClassAlias: SharedObject keeps the plain data of objects (SharedObject.as); the
// alias is remembered for getClassByAlias.
package flash.net
{
	public function registerClassAlias(aliasName:String, classObject:Class):void
	{
		SharedObject.aliases[aliasName] = classObject;
	}
}
