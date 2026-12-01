package
{
	// classes: constructors, override, super, statics, getters/setters, is/as, untyped access, closures
	public class T_Classes
	{
		public static function run():void
		{
			var a:Animal = new Animal();
			var d:Dog = new Dog("rex");
			trace(a.speak(), d.speak());
			var asAnimal:Animal = d;
			trace(asAnimal.describe());
			trace(d.superSpeak());
			trace(Animal.created);
			trace(d is Animal, a is Dog, (a as Dog) == null);
			d.age = -5;
			trace(d.age);
			d.age += 3;
			trace(d.age);
			d.age++;
			trace(d.age);
			trace(a.legs(), a.legs(2));
			trace(Helper.twice(), Helper.twice(5));
			trace(d.tricks);
			var u:* = d;
			trace(u.speak(), u.name, u.age);
			u.age = 7;
			trace(d.age);
			var f:Function = d.speak;
			trace(f());
			trace(f == d.speak);
			var field:String = "name";
			trace(d[field]);
			d[field] = "max";
			trace(d.speak());
			Helper.setProp(a, "weight", 7);
			trace(a.weight);
			var box:Box = new Box();
			Helper.setProp(box, "size", 9);
			trace(box.size);
		}
	}
}
