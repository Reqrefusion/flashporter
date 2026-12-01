package flash.system
{
	public class LoaderContext
	{
		public var checkPolicyFile:Boolean;
		public var applicationDomain:ApplicationDomain;
		public var securityDomain:Object;
		public var allowCodeImport:Boolean = true;
		public var allowLoadBytesCodeExecution:Boolean = true;
		public var parameters:Object;
		public var requestedContentParent:Object;
		public var imageDecodingPolicy:String = "onDemand";

		public function LoaderContext(checkPolicyFile:Boolean = false, applicationDomain:ApplicationDomain = null, securityDomain:Object = null)
		{
			this.checkPolicyFile = checkPolicyFile;
			this.applicationDomain = applicationDomain;
			this.securityDomain = securityDomain;
		}
	}
}
