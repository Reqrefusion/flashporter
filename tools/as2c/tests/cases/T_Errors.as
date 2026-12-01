package
{
	import flash.errors.IOError;
	import flash.utils.getDefinitionByName;

	// Errors are objects (tools/as2c/lib/Error.as): message, name, errorID, toString, subclasses,
	// the game's own Error subclasses. A catch matches by the thrown value's type; any value can be
	// thrown. Errors the runtime makes (getDefinitionByName) are objects of the same classes.
	public class T_Errors
	{
		public static function run():void
		{
			try { throw new Error("boom"); } catch (e:Error) { trace(e.message, e.name, e.errorID, e); }
			try { throw new RangeError("far", 7); } catch (e2:TypeError) { trace("wrong"); } catch (e3:RangeError) { trace(e3, e3.errorID, e3 is Error); }
			try { throw new IOError("disk"); } catch (e4:Error) { trace(e4.name, String(e4)); }
			try { throw new MyError("mine"); } catch (e5:MyError) { trace(e5.code, e5.message, e5); }
			try { throw "just text"; } catch (e6:Error) { trace("wrong"); } catch (e7:String) { trace(e7); }
			try { throw 42; } catch (e8:*) { trace(e8 + 1); }
			try { getDefinitionByName("Nope"); } catch (e9:ReferenceError) { trace(e9.errorID, e9.message); }
			var empty:Error = new Error();
			trace(empty, empty.message == "");
			try {
				try { throw new ArgumentError("in"); } finally { trace("finally"); }
			} catch (e10:ArgumentError) { trace("outer", e10.message); }
		}
	}
}
