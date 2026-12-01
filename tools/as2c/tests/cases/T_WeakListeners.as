// Listeners held weakly (EventDispatcher useWeakReference; the Stage keeps its METHOD listeners' objects
// weakly, an ADAPTATION against Flixel 1's FlxButton leak): an object that is still referenced keeps
// getting events through any number of collections (the collector stress run collects at every
// allocation), removeEventListener finds a weak entry, a function expression on the Stage stays.
import flash.display.Stage;
import flash.events.Event;
import flash.events.EventDispatcher;

public class T_WeakListeners
{
	public var name:String;
	public var got:int = 0;

	public function T_WeakListeners(name:String)
	{
		this.name = name;
	}

	public function onPing(e:Event):void
	{
		got++;
	}

	public static function run():void
	{
		var stage:Stage = new Stage();
		var a:T_WeakListeners = new T_WeakListeners("a");
		var b:T_WeakListeners = new T_WeakListeners("b");
		var plain:EventDispatcher = new EventDispatcher();
		var c:T_WeakListeners = new T_WeakListeners("c");
		var fromClosure:int = 0;
		stage.addEventListener("ping", a.onPing);
		stage.addEventListener("ping", a.onPing); // once only
		stage.addEventListener("ping", b.onPing);
		stage.addEventListener("ping", function(e:Event):void { fromClosure++; });
		plain.addEventListener("ping", c.onPing, false, 0, true);
		for (var round:int = 0; round < 20; round++) {
			var junk:Array = [];
			for (var i:int = 0; i < 200; i++)
				junk.push("j" + i + round);
			stage.dispatchEvent(new Event("ping"));
			plain.dispatchEvent(new Event("ping"));
			if (round == 9)
				stage.removeEventListener("ping", b.onPing);
		}
		trace(a.got, b.got, c.got, fromClosure, stage.hasEventListener("ping"));
	}
}
