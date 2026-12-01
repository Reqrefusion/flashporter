package flash.utils
{
	public function clearInterval(id:uint):void
	{
		TimerQueue.remove(id);
	}
}
