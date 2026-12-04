"""as2c: players of sound modules that games carry with them, so that their songs can be made ready on the PC.

Before Flash Player 10 a program could not play samples as it made them: such a player computes the whole song (some
10 MB, tens of millions of steps) and plays it as a SWF. That is a second on a PC of 2009 and half a minute without a
picture on a 3DS. port.py lets the game's own player compute each module file once, in the PC program (host_main.c
--songs), and keeps the sound as a .dsp; the line put in front of the player's function here plays that file. A song
without one (a module the program made or changed) is computed as before.

A player is a library that several games have, found by its class and all its members; nothing here may name a game.
Output for port.py: gen/players.txt, a line "class method source" for each one found.
"""
from parse import Node, Parser

PLAYERS = [
    # Haxe modplayer (ModPlayer.hx + DynSound.hx: ProTracker modules, 44100 Hz mono, played when all of it is made)
    {
        "class": "ModPlayer",
        "has": ("playBytes", "parseData", "genWaveform", "calcSegment", "beginPlayback",
                "repeating", "stopnow", "onProgress", "wave"),
        "play": "playBytes",
        "first": "if (SwfSound.prepared(%(arg)s, repeating)) { stopnow = false; %(arg)s.length = 0; "
                 "if (onProgress != null) { onProgress(100); } return; }",
        "imports": ["flash.media.SwfSound"],
    },
]


def _statements(text, line):
    f = Parser("package { class P { function f():void { %s } } }" % text, "players.py").parse_file()
    body = next(m for m in f.classes[0].members if m.name == "f").body.body

    def at(n):
        if isinstance(n, Node):
            n.line = line
            if hasattr(n, "end_line"):
                n.end_line = line
            for v in n.__dict__.values():
                at(v)
        elif isinstance(n, (list, tuple)):
            for v in n:
                at(v)
    at(body)
    return body


def use_prepared(files):
    """puts the question for a ready song first in every known player. -> [(class node, method, File)]"""
    found = []
    for f in files:
        for c in f.classes:
            for p in PLAYERS:
                members = {m.name: m for m in c.members}
                fn = members.get(p["play"])
                if c.name != p["class"] or any(n not in members for n in p["has"]) or fn.kind != "Function" \
                        or fn.body is None or len(fn.params) != 1:
                    continue
                fn.body.body[:0] = _statements(p["first"] % {"arg": fn.params[0].name}, fn.body.line)
                f.imports += [i for i in p["imports"] if i not in f.imports]
                found.append((c, p["play"], f))
    return found
