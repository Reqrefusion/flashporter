// flash.xml.XMLNode: the old (AS2) XML document model. Programs read XML with E4X (the XML class);
// this one keeps its tree of nodes.
package flash.xml
{
	public class XMLNode
	{
		public var nodeType:uint;
		public var nodeName:String;
		public var nodeValue:String;
		public var attributes:Object = {};
		public var parentNode:XMLNode;
		public var childNodes:Array = [];

		public function XMLNode(type:uint, value:String)
		{
			nodeType = type;
			if (type == 1)
				nodeName = value;
			else
				nodeValue = value;
		}

		public function get firstChild():XMLNode { return childNodes.length > 0 ? childNodes[0] : null; }
		public function get lastChild():XMLNode { return childNodes.length > 0 ? childNodes[childNodes.length - 1] : null; }

		public function appendChild(node:XMLNode):void
		{
			node.parentNode = this;
			childNodes.push(node);
		}

		public function hasChildNodes():Boolean { return childNodes.length > 0; }
		// the node as XML text, its attributes and children too (only "<name/>" before: audit, T_AuditLib)
		public function toString():String
		{
			if (nodeType != 1)
				return escapeText(nodeValue == null ? "" : nodeValue);
			var out:String = "<" + nodeName;
			for (var k:String in attributes)
				out += " " + k + "=\"" + escapeText(String(attributes[k])).split("\"").join("&quot;") + "\"";
			if (childNodes.length == 0)
				return out + " />";
			out += ">";
			for (var i:int = 0; i < childNodes.length; i++)
				out += (childNodes[i] as XMLNode).toString();
			return out + "</" + nodeName + ">";
		}

		private static function escapeText(s:String):String
		{
			return s.split("&").join("&amp;").split("<").join("&lt;").split(">").join("&gt;");
		}
	}
}
