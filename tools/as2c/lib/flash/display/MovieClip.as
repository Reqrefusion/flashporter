// flash.display.MovieClip: a code-made MovieClip has one frame. A SWF loaded with Loader.loadBytes has
// its frame COUNT (from the SWF header) but nothing of its pictures or frame scripts: its playhead still
// moves one frame per stage frame while it plays, so a game that waits for a frame of it goes on.
// The Blocks Cometh starts a game only when its transition clip reaches frame 12 (titleScreen.update:
// mc.gotoAndPlay(0) ... mc.currentFrame == 12): with currentFrame always 1 the title screen never left
// (2026-11-21, a long run on the 3DS).
package flash.display
{
	import flash.utils.TimerQueue;

	public dynamic class MovieClip extends Sprite
	{
		public var enabled:Boolean = true;
		private var _playing:Boolean = true;
		private var _frame:int = 1;
		private var _frames:int = 1;
		private var _listed:Boolean = false;
		// the clips with more than one frame that play: Stage.enterFrame moves them (advanceAll)
		private static var _moving:Array = [];

		public function MovieClip()
		{
			super();
		}

		public function get currentFrame():int { return _frame; }
		public function get totalFrames():int { return _frames; }
		public function get framesLoaded():int { return _frames; }
		public function get isPlaying():Boolean { return _playing; }

		// Loader.loadBytes: the frame count of the SWF
		public function setTimeline(frames:int):void
		{
			_frames = frames > 1 ? frames : 1;
			_frame = 1;
			moving();
		}

		private function moving():void
		{
			var want:Boolean = _playing && _frames > 1;
			if (want && !_listed) {
				_moving.push(this);
				_listed = true;
			} else if (!want && _listed) {
				_moving.splice(_moving.indexOf(this), 1);
				_listed = false;
			}
		}

		private function frameOf(frame:Object):int
		{
			var f:int = frame is String ? 1 : int(frame); // a label: no labels without the timeline
			return f < 1 ? 1 : (f > _frames ? _frames : f);
		}

		public function play():void { _playing = true; moving(); }
		public function stop():void { _playing = false; moving(); }
		public function nextFrame():void { if (_frame < _frames) _frame++; _playing = false; moving(); }
		public function prevFrame():void { if (_frame > 1) _frame--; _playing = false; moving(); }
		public function gotoAndStop(frame:Object, scene:String = null):void { _frame = frameOf(frame); _playing = false; moving(); }
		public function gotoAndPlay(frame:Object, scene:String = null):void { _frame = frameOf(frame); _playing = true; moving(); }

		// once per stage frame, before ENTER_FRAME (Flash moves the playheads first). At the last frame the
		// clip stops: its frame scripts (a transition's stop() at the end) do not run here, and looping
		// played the frame a game waits for again: The Blocks Cometh's game screen started over every
		// 30 frames (titleScreen/BlocksGameScreen switch state at frame 12 of the transition).
		public static function advanceAll():void
		{
			for (var i:int = 0; i < _moving.length; i++) {
				var mc:MovieClip = _moving[i] as MovieClip;
				if (mc._frame < mc._frames)
					mc._frame++;
				if (mc._frame >= mc._frames) {
					mc._playing = false;
					mc._listed = false;
					_moving.splice(i, 1);
					i--;
				}
			}
		}

		// a frame script (the timeline code of a compiled SWF): the one frame there is runs it once,
		// when the clip enters it (the next frame)
		public function addFrameScript(...args):void
		{
			for (var i:int = 0; i + 1 < args.length; i += 2) {
				if (int(args[i]) == 0 && args[i + 1] is Function)
					flash.utils.TimerQueue.add(args[i + 1] as Function, 0, [], false);
			}
		}

		public var currentLabel:String;
		public var currentFrameLabel:String;
		public var currentScene:Object;
		public var scenes:Array = [];
		public var trackAsMenu:Boolean = false;
	}
}
