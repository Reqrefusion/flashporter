// flash.filesystem.FileStream (Adobe AIR): a File's text (see File) read into a ByteArray on open,
// written back on close. A missing file opened to read: Flash's IOError #3003.
package flash.filesystem
{
	import flash.errors.IOError;
	import flash.events.EventDispatcher;
	import flash.utils.ByteArray;

	public class FileStream extends EventDispatcher
	{
		private var file:File;
		private var mode:String;
		private var bytes:ByteArray;

		public function FileStream()
		{
			super();
		}

		public function open(file:File, fileMode:String):void
		{
			this.file = file;
			mode = fileMode;
			bytes = new ByteArray();
			var text:String = NativeFile.readData(file.nativePath);
			if (text == null && fileMode == FileMode.READ)
				throw new IOError("Error #3003: File or directory does not exist.", 3003);
			if (text != null && fileMode != FileMode.WRITE) {
				bytes.writeUTFBytes(text);
				bytes.position = fileMode == FileMode.APPEND ? bytes.length : 0;
			}
		}

		public function openAsync(file:File, fileMode:String):void
		{
			open(file, fileMode);
		}

		public function close():void
		{
			if (bytes != null && mode != FileMode.READ) {
				bytes.position = 0;
				NativeFile.writeData(file.nativePath, bytes.readUTFBytes(bytes.length));
			}
			bytes = null;
		}

		public function get bytesAvailable():uint { return bytes != null ? bytes.bytesAvailable : 0; }
		public function get position():Number { return bytes != null ? bytes.position : 0; }
		public function set position(value:Number):void { if (bytes != null) bytes.position = uint(value); }

		public function readUTFBytes(length:uint):String { return bytes.readUTFBytes(length); }
		public function readMultiByte(length:uint, charSet:String):String { return bytes.readUTFBytes(length); }
		public function readUTF():String { return bytes.readUTF(); }
		public function readByte():int { return bytes.readByte(); }
		public function readUnsignedByte():uint { return bytes.readUnsignedByte(); }
		public function readInt():int { return bytes.readInt(); }
		public function readBytes(target:ByteArray, offset:uint = 0, length:uint = 0):void { bytes.readBytes(target, offset, length); }

		public function writeUTFBytes(value:String):void { bytes.writeUTFBytes(value); }
		public function writeMultiByte(value:String, charSet:String):void { bytes.writeUTFBytes(value); }
		public function writeUTF(value:String):void { bytes.writeUTF(value); }
		public function writeByte(value:int):void { bytes.writeByte(value); }
		public function writeInt(value:int):void { bytes.writeInt(value); }
		public function writeBytes(source:ByteArray, offset:uint = 0, length:uint = 0):void { bytes.writeBytes(source, offset, length); }
		public function truncate():void { bytes.length = bytes.position; }
	}
}
