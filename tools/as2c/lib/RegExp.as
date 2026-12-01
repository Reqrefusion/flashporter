// The AS3 top-level RegExp written in AS3 (ECMA-262 15.10 with the AS3 flags g i m s x): a parser
// to a node tree and a backtracking matcher. Also the RegExp work of String.match / replace /
// search / split (emit.py routes those calls here when the argument is a RegExp).
//
// Nodes (Arrays): [0 = kind, ...]
//   CHAR  [1, code]                 ANY   [2]              CLASS [3, ranges[], negate]
//   BOL   [4]  EOL [5]  WORDB [6]  NWORDB [7]               BACKREF [8, group]
//   GROUP [9, alternatives[[node...]...], capture index or -1, look: 0 none 1 ahead 2 not ahead]
//   REPEAT [10, node, min, max (-1 = no limit), greedy]
package
{
	public dynamic class RegExp
	{
		public var source:String;
		public var global:Boolean;
		public var ignoreCase:Boolean;
		public var multiline:Boolean;
		public var dotall:Boolean;
		public var extended:Boolean;
		public var lastIndex:int = 0;

		private var _tree:Array;        // alternatives of the whole pattern
		private var _groups:int = 0;
		private var _p:int;             // parser position
		private var _s:String;          // the subject while matching
		private var _caps:Array;        // [start, end] per group while matching

		public function RegExp(re:* = undefined, flags:String = "")
		{
			if (re is RegExp) {
				var r:RegExp = re as RegExp;
				init(r.source, flags != "" ? flags : r.flagText());
			} else
				init(re === undefined ? "(?:)" : String(re), flags == null ? "" : flags);
		}

		private function flagText():String
		{
			return (global ? "g" : "") + (ignoreCase ? "i" : "") + (multiline ? "m" : "") + (dotall ? "s" : "") + (extended ? "x" : "");
		}

		private function init(pattern:String, flags:String):void
		{
			source = pattern;
			global = flags.indexOf("g") >= 0;
			ignoreCase = flags.indexOf("i") >= 0;
			multiline = flags.indexOf("m") >= 0;
			dotall = flags.indexOf("s") >= 0;
			extended = flags.indexOf("x") >= 0;
			_p = 0;
			_groups = 0;
			var src:String = pattern;
			if (extended) { // x: white space and # comments outside classes are not part of the pattern
				var out:String = "";
				var inClass:Boolean = false;
				for (var i:int = 0; i < src.length; i++) {
					var c:String = src.charAt(i);
					if (c == "\\") { out += c + src.charAt(i + 1); i++; continue; }
					if (c == "[") inClass = true;
					else if (c == "]") inClass = false;
					if (!inClass && (c == " " || c == "\t" || c == "\n" || c == "\r")) continue;
					if (!inClass && c == "#") { while (i < src.length && src.charAt(i) != "\n") i++; continue; }
					out += c;
				}
				src = out;
			}
			_s = src;
			_tree = parseAlternatives();
		}

		public function toString():String
		{
			return "/" + source + "/" + flagText();
		}

		// ---- parser --------------------------------------------------------------------------------
		private function peek():String { return _s.charAt(_p); }
		private function atEnd():Boolean { return _p >= _s.length; }

		private function parseAlternatives():Array
		{
			var alts:Array = [parseSequence()];
			while (!atEnd() && peek() == "|") {
				_p++;
				alts.push(parseSequence());
			}
			return alts;
		}

		private function parseSequence():Array
		{
			var seq:Array = [];
			while (!atEnd() && peek() != "|" && peek() != ")") {
				var atom:Array = parseAtom();
				if (atom == null)
					continue;
				seq.push(parseQuantifier(atom));
			}
			return seq;
		}

		private function parseQuantifier(atom:Array):Array
		{
			if (atEnd())
				return atom;
			var c:String = peek();
			var min:int = -2, max:int = -1;
			if (c == "*") { min = 0; max = -1; _p++; }
			else if (c == "+") { min = 1; max = -1; _p++; }
			else if (c == "?") { min = 0; max = 1; _p++; }
			else if (c == "{") {
				var close:int = _s.indexOf("}", _p);
				var body:String = close > 0 ? _s.substring(_p + 1, close) : "";
				if (close > 0 && isCount(body)) {
					var parts:Array = body.split(",");
					min = int(parts[0]);
					max = parts.length == 1 ? min : (parts[1] == "" ? -1 : int(parts[1]));
					_p = close + 1;
				}
			}
			if (min == -2)
				return atom;
			var greedy:Boolean = true;
			if (!atEnd() && peek() == "?") { greedy = false; _p++; }
			return [10, atom, min, max, greedy];
		}

		// "3", "3,", "3,5" (the inside of a {n,m} quantifier)
		private static function isCount(b:String):Boolean
		{
			var comma:int = b.indexOf(",");
			var a:String = comma < 0 ? b : b.substring(0, comma);
			var c:String = comma < 0 ? "0" : b.substring(comma + 1);
			if (a.length == 0)
				return false;
			for (var i:int = 0; i < a.length; i++) if (a.charAt(i) < "0" || a.charAt(i) > "9") return false;
			for (i = 0; i < c.length; i++) if (c.charAt(i) < "0" || c.charAt(i) > "9") return false;
			return true;
		}

		private function parseAtom():Array
		{
			var c:String = _s.charAt(_p++);
			if (c == ".") return [2];
			if (c == "^") return [4];
			if (c == "$") return [5];
			if (c == "[") return parseClass();
			if (c == "(") {
				var look:int = 0, capture:int = -1;
				if (_s.substr(_p, 2) == "?:") _p += 2;
				else if (_s.substr(_p, 2) == "?=") { _p += 2; look = 1; }
				else if (_s.substr(_p, 2) == "?!") { _p += 2; look = 2; }
				else if (_s.substr(_p, 2) == "?P" || _s.substr(_p, 2) == "?<") { // named group: (?P<name>...) / (?<name>...)
					var gt:int = _s.indexOf(">", _p);
					_p = gt + 1;
					capture = ++_groups;
				} else capture = ++_groups;
				var alts:Array = parseAlternatives();
				if (!atEnd() && peek() == ")") _p++;
				return [9, alts, capture, look];
			}
			if (c == "\\") return parseEscape(false);
			return [1, c.charCodeAt(0)];
		}

		private function classEscape(e:String):Array
		{
			// ranges [lo, hi, lo, hi...] for \d \w \s
			if (e == "d") return [48, 57];
			if (e == "w") return [48, 57, 65, 90, 95, 95, 97, 122];
			if (e == "s") return [9, 13, 32, 32, 160, 160, 0x2028, 0x2029, 0xFEFF, 0xFEFF];
			return null;
		}

		private function escapeCode(e:String):int
		{
			if (e == "n") return 10;
			if (e == "r") return 13;
			if (e == "t") return 9;
			if (e == "f") return 12;
			if (e == "v") return 11;
			if (e == "0") return 0;
			if (e == "x") { var h:int = parseInt(_s.substr(_p, 2), 16); _p += 2; return h; }
			if (e == "u") { var u:int = parseInt(_s.substr(_p, 4), 16); _p += 4; return u; }
			return e.charCodeAt(0);
		}

		private function parseEscape(inClass:Boolean):Array
		{
			var e:String = _s.charAt(_p++);
			var r:Array = classEscape(e.toLowerCase());
			if (r != null)
				return [3, r, e != e.toLowerCase()];
			if (!inClass) {
				if (e == "b") return [6];
				if (e == "B") return [7];
				if (e >= "1" && e <= "9") {
					var n:String = e;
					while (!atEnd() && peek() >= "0" && peek() <= "9" && int(n + peek()) <= _groups) n += _s.charAt(_p++);
					return [8, int(n)];
				}
			}
			return [1, escapeCode(e)];
		}

		private function parseClass():Array
		{
			var negate:Boolean = false;
			if (peek() == "^") { negate = true; _p++; }
			var ranges:Array = [];
			var first:Boolean = true;
			while (!atEnd() && (peek() != "]" || first)) {
				first = false;
				var lo:int;
				var c:String = _s.charAt(_p++);
				if (c == "\\") {
					var e:Array = parseEscape(true);
					if (e[0] == 3) {
						if (e[2]) // \D \W \S inside a class: the complement
							ranges = ranges.concat(complement(e[1]));
						else
							ranges = ranges.concat(e[1]);
						continue;
					}
					lo = e[1];
				} else lo = c.charCodeAt(0);
				var hi:int = lo;
				if (peek() == "-" && _s.charAt(_p + 1) != "]" && _p + 1 < _s.length) {
					_p++;
					var c2:String = _s.charAt(_p++);
					hi = c2 == "\\" ? parseEscape(true)[1] : c2.charCodeAt(0);
				}
				ranges.push(lo, hi);
			}
			_p++; // ]
			return [3, ranges, negate];
		}

		private static function complement(r:Array):Array
		{
			var out:Array = [];
			var from:int = 0;
			var sorted:Array = [];
			for (var i:int = 0; i < r.length; i += 2) sorted.push([r[i], r[i + 1]]);
			sorted.sortOn("0", Array.NUMERIC);
			for (i = 0; i < sorted.length; i++) {
				if (sorted[i][0] > from) out.push(from, sorted[i][0] - 1);
				from = Math.max(from, sorted[i][1] + 1);
			}
			out.push(from, 0xFFFF);
			return out;
		}

		// ---- matcher ------------------------------------------------------------------------------
		private static function fold(c:int):int
		{
			if (c >= 65 && c <= 90) return c + 32;
			if (c >= 192 && c <= 222 && c != 215) return c + 32;
			return c;
		}

		private function inClass(node:Array, c:int):Boolean
		{
			var r:Array = node[1];
			var hit:Boolean = false;
			for (var i:int = 0; i < r.length && !hit; i += 2) {
				if (c >= r[i] && c <= r[i + 1]) hit = true;
				else if (ignoreCase) {
					var f:int = fold(c);
					var u:int = (c >= 97 && c <= 122) ? c - 32 : c;
					if ((f >= r[i] && f <= r[i + 1]) || (u >= r[i] && u <= r[i + 1])) hit = true;
				}
			}
			return hit != node[2];
		}

		private function isWord(i:int):Boolean
		{
			if (i < 0 || i >= _s.length) return false;
			var c:int = _s.charCodeAt(i);
			return (c >= 48 && c <= 57) || (c >= 65 && c <= 90) || (c >= 97 && c <= 122) || c == 95;
		}

		private function isLineEnd(c:int):Boolean
		{
			return c == 10 || c == 13 || c == 0x2028 || c == 0x2029;
		}

		// does node match one step at pos? the end position, or -1 (single-width nodes only)
		private function single(node:Array, pos:int):int
		{
			var k:int = node[0];
			if (k == 1) {
				if (pos >= _s.length) return -1;
				var c:int = _s.charCodeAt(pos);
				return (c == node[1] || (ignoreCase && fold(c) == fold(node[1]))) ? pos + 1 : -1;
			}
			if (k == 2) return (pos < _s.length && (dotall || !isLineEnd(_s.charCodeAt(pos)))) ? pos + 1 : -1;
			if (k == 3) return (pos < _s.length && inClass(node, _s.charCodeAt(pos))) ? pos + 1 : -1;
			return -2; // not a single-width node
		}

		// matches seq[i..] at pos, then calls next(pos); the end position or -1
		private function matchSeq(seq:Array, i:int, pos:int, next:Function):int
		{
			if (i >= seq.length)
				return next(pos);
			var node:Array = seq[i];
			var k:int = node[0];
			var s:int = single(node, pos);
			if (s != -2)
				return s < 0 ? -1 : matchSeq(seq, i + 1, s, next);
			var self:RegExp = this;
			if (k == 4) {
				if (pos == 0 || (multiline && isLineEnd(_s.charCodeAt(pos - 1)))) return matchSeq(seq, i + 1, pos, next);
				return -1;
			}
			if (k == 5) {
				if (pos == _s.length || (multiline && isLineEnd(_s.charCodeAt(pos)))) return matchSeq(seq, i + 1, pos, next);
				return -1;
			}
			if (k == 6 || k == 7) {
				var b:Boolean = isWord(pos - 1) != isWord(pos);
				return (b == (k == 6)) ? matchSeq(seq, i + 1, pos, next) : -1;
			}
			if (k == 8) {
				var cap:Array = _caps[node[1]];
				if (cap == null || cap[0] < 0) return matchSeq(seq, i + 1, pos, next);
				var text:String = _s.substring(cap[0], cap[1]);
				var here:String = _s.substr(pos, text.length);
				if (ignoreCase ? here.toLowerCase() != text.toLowerCase() : here != text) return -1;
				return matchSeq(seq, i + 1, pos + text.length, next);
			}
			if (k == 9)
				return matchGroup(node, pos, function(p:int):int { return self.matchSeq(seq, i + 1, p, next); });
			if (k == 10)
				return matchRepeat(node, 0, pos, -1, function(p:int):int { return self.matchSeq(seq, i + 1, p, next); });
			return -1;
		}

		private function matchGroup(node:Array, pos:int, next:Function):int
		{
			var alts:Array = node[1];
			var capture:int = node[2];
			var look:int = node[3];
			var self:RegExp = this;
			if (look != 0) {
				var saved:Array = copyCaps();
				var found:Boolean = false;
				for (var a:int = 0; a < alts.length && !found; a++)
					if (matchSeq(alts[a], 0, pos, function(p:int):int { return p; }) >= 0)
						found = true;
				if (look == 2) _caps = saved;
				if (found != (look == 1)) { _caps = saved; return -1; }
				return next(pos);
			}
			for (var i:int = 0; i < alts.length; i++) {
				var before:Array = capture >= 0 ? _caps[capture] : null;
				var r:int = matchSeq(alts[i], 0, pos, function(p:int):int {
					var old:Array = capture >= 0 ? self._caps[capture] : null;
					if (capture >= 0) self._caps[capture] = [pos, p];
					var e:int = next(p);
					if (e < 0 && capture >= 0) self._caps[capture] = old;
					return e;
				});
				if (r >= 0) return r;
				if (capture >= 0) _caps[capture] = before;
			}
			return -1;
		}

		private function matchRepeat(node:Array, count:int, pos:int, lastPos:int, next:Function):int
		{
			var min:int = node[2], max:int = node[3], greedy:Boolean = node[4];
			var self:RegExp = this;
			var canMore:Boolean = (max < 0 || count < max) && pos != lastPos; // an empty step does not repeat
			var more:Function = function():int {
				return self.matchSeq([node[1]], 0, pos, function(p:int):int { return self.matchRepeat(node, count + 1, p, pos, next); });
			};
			if (count < min)
				return (max < 0 || count < max) ? self.matchSeq([node[1]], 0, pos, function(p:int):int { return self.matchRepeat(node, count + 1, p, -1, next); }) : -1;
			if (greedy) {
				if (canMore) {
					var r:int = more();
					if (r >= 0) return r;
				}
				return next(pos);
			}
			var e:int = next(pos);
			if (e >= 0) return e;
			return canMore ? more() : -1;
		}

		private function copyCaps():Array
		{
			var c:Array = [];
			for (var i:int = 0; i < _caps.length; i++) c.push(_caps[i] == null ? null : [_caps[i][0], _caps[i][1]]);
			return c;
		}

		// the first match at or after `from`: [start, end, caps] or null
		private function run(s:String, from:int):Array
		{
			_s = s;
			for (var start:int = from; start <= s.length; start++) {
				_caps = [];
				for (var g:int = 0; g <= _groups; g++) _caps.push(null);
				var end:int = -1;
				for (var a:int = 0; a < _tree.length && end < 0; a++)
					end = matchSeq(_tree[a], 0, start, function(p:int):int { return p; });
				if (end >= 0)
					return [start, end, _caps];
			}
			return null;
		}

		private function result(s:String, m:Array):Array
		{
			var out:Array = [s.substring(m[0], m[1])];
			for (var g:int = 1; g <= _groups; g++) {
				var c:Array = m[2][g];
				out.push(c == null ? undefined : s.substring(c[0], c[1]));
			}
			return out;
		}

		// ---- AS3 API --------------------------------------------------------------------------------
		public function exec(str:String = ""):Object
		{
			if (str == null)
				str = "null";
			var from:int = global ? lastIndex : 0;
			if (from > str.length) { lastIndex = 0; return null; }
			var m:Array = run(str, from);
			if (m == null) { if (global) lastIndex = 0; return null; }
			if (global) lastIndex = m[1] == m[0] && m[1] == from ? m[1] : m[1];
			return result(str, m);
		}

		public function test(str:String = ""):Boolean
		{
			return exec(str) != null;
		}

		// String.match(re)
		public static function stringMatch(s:String, re:RegExp):Array
		{
			if (!re.global) {
				var one:Object = re.exec(s);
				return one == null ? null : one as Array;
			}
			var all:Array = [];
			var from:int = 0;
			while (from <= s.length) {
				var m:Array = re.run(s, from);
				if (m == null) break;
				all.push(s.substring(m[0], m[1]));
				from = m[1] > m[0] ? m[1] : m[1] + 1;
			}
			re.lastIndex = 0;
			return all.length == 0 ? null : all;
		}

		// String.search(re)
		public static function stringSearch(s:String, re:RegExp):int
		{
			var m:Array = re.run(s, 0);
			return m == null ? -1 : m[0];
		}

		// String.replace(re, String with $& $1..$99 $` $' $$ | Function(match, groups..., index, input))
		public static function stringReplace(s:String, re:RegExp, repl:*):String
		{
			var out:String = "";
			var from:int = 0;
			var last:int = 0;
			while (from <= s.length) {
				var m:Array = re.run(s, from);
				if (m == null) break;
				out += s.substring(last, m[0]);
				var r:Array = re.result(s, m);
				if (repl is Function) {
					var args:Array = r.slice();
					args.push(m[0], s);
					out += String((repl as Function).apply(null, args));
				} else
					out += expand(String(repl), r, s, m[0], m[1]);
				last = m[1];
				if (!re.global) break;
				from = m[1] > m[0] ? m[1] : m[1] + 1;
				if (m[1] == m[0] && m[0] < s.length) { out += s.charAt(m[0]); last = m[0] + 1; }
			}
			re.lastIndex = 0;
			return out + s.substring(last);
		}

		private static function expand(t:String, r:Array, s:String, start:int, end:int):String
		{
			var out:String = "";
			for (var i:int = 0; i < t.length; i++) {
				var c:String = t.charAt(i);
				if (c != "$" || i + 1 >= t.length) { out += c; continue; }
				var d:String = t.charAt(i + 1);
				if (d == "$") { out += "$"; i++; }
				else if (d == "&") { out += r[0]; i++; }
				else if (d == "`") { out += s.substring(0, start); i++; }
				else if (d == "'") { out += s.substring(end); i++; }
				else if (d >= "0" && d <= "9") {
					var n:int = int(d);
					var len:int = 1;
					if (i + 2 < t.length && t.charAt(i + 2) >= "0" && t.charAt(i + 2) <= "9" && int(t.substr(i + 1, 2)) < r.length) { n = int(t.substr(i + 1, 2)); len = 2; }
					if (n > 0 && n < r.length) { out += r[n] === undefined ? "" : r[n]; i += len; }
					else out += c;
				} else out += c;
			}
			return out;
		}

		// String.split(re, limit)
		public static function stringSplit(s:String, re:RegExp, limit:uint = 0x7FFFFFFF):Array
		{
			var out:Array = [];
			if (s.length == 0)
				return re.run(s, 0) != null ? [] : [""];
			var last:int = 0;
			var from:int = 0;
			while (from < s.length && out.length < limit) {
				var m:Array = re.run(s, from);
				if (m == null || m[0] >= s.length) break;
				if (m[1] == m[0] && m[0] == last) { from = m[0] + 1; continue; }
				out.push(s.substring(last, m[0]));
				for (var g:int = 1; g < m[2].length && out.length < limit; g++)
					out.push(m[2][g] == null ? undefined : s.substring(m[2][g][0], m[2][g][1]));
				last = m[1];
				from = m[1] > m[0] ? m[1] : m[1] + 1;
			}
			if (out.length < limit)
				out.push(s.substring(last));
			return out;
		}
	}
}
