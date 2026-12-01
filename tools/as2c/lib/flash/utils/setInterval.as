package flash.utils
{
	public function setInterval(closure:Function, delay:Number, ...args):uint
	{
		return TimerQueue.add(closure, delay, args, true);
	}
}
