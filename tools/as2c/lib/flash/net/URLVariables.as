// flash.net.URLVariables: a dynamic object of name = value pairs, written as
// "a=1&b=x%20y" (encodeURIComponent of the values, Flash's order: as added).
package flash.net
{
	public dynamic class URLVariables
	{
		public function URLVariables(source:String = null)
		{
			if (source != null)
				decode(source);
		}

		public function decode(source:String):void
		{
			var pairs:Array = source.split("&");
			for (var i:int = 0; i < pairs.length; i++) {
				var pair:String = pairs[i];
				if (pair.length == 0)
					continue;
				var eq:int = pair.indexOf("=");
				if (eq < 0)
					throw new Error("Error #2101: The String passed to URLVariables.decode() must be a URL-encoded query string containing name/value pairs.", 2101);
				// %XX as UTF-8 (unescape read each byte as a character: %C3%BC was "Ã¼"; audit, T_AuditLib)
				var name:String = decodeURIComponent(pair.substring(0, eq).split("+").join(" "));
				var value:String = decodeURIComponent(pair.substring(eq + 1).split("+").join(" "));
				var old:* = this[name];
				if (old === undefined)
					this[name] = value;
				else if (old is Array)
					(old as Array).push(value);
				else
					this[name] = [old, value];
			}
		}

		public function toString():String
		{
			var out:Array = [];
			for (var k:String in this) {
				var v:* = this[k];
				if (v is Array) {
					for (var i:int = 0; i < (v as Array).length; i++)
						out.push(encodeURIComponent(k) + "=" + encodeURIComponent(String(v[i])));
				} else
					out.push(encodeURIComponent(k) + "=" + encodeURIComponent(String(v)));
			}
			return out.join("&");
		}
	}
}
