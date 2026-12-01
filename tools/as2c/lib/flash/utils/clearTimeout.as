package flash.utils
{
	public function clearTimeout(id:uint):void
	{
		TimerQueue.remove(id);
	}
}
