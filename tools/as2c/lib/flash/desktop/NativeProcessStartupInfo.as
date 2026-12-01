package flash.desktop
{
	import flash.filesystem.File;

	public class NativeProcessStartupInfo
	{
		public var executable:File;
		public var arguments:Vector.<String> = new Vector.<String>();
		public var workingDirectory:File;

		public function NativeProcessStartupInfo()
		{
		}
	}
}
