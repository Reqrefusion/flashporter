package flash.utils
{
	public function setTimeout(closure:Function, delay:Number, ...args):uint
	{
		return TimerQueue.add(closure, delay, args, false);
	}
}
