#!/usr/bin/env python3
"""Generate a macOS .keylayout equivalent to Linux xkb "us(altgr-intl)".

Inputs (from upstream X.org / xkeyboard-config):
  symbols/us                      (xkeyboard-config)
  nls/en_US.UTF-8/Compose.pre     (libX11)  - dead key sequences
  include/X11/keysymdef.h         (xorgproto) - keysym name -> Unicode

Usage: make_keylayout.py <data-dir> <output.keylayout>

Option (either side) plays the role of AltGr; macOS does not let a
keyboard layout tell left and right Option apart.
"""
import re
import sys
import unicodedata
from pathlib import Path

LAYOUT_NAME = "US International AltGr Dead Keys"
LAYOUT_ID = -19841  # any negative number unique among installed custom layouts

# xkb key name -> macOS virtual key code (ANSI positions)
XKB_TO_MAC = {
    "AE01": 18, "AE02": 19, "AE03": 20, "AE04": 21, "AE05": 23, "AE06": 22,
    "AE07": 26, "AE08": 28, "AE09": 25, "AE10": 29, "AE11": 27, "AE12": 24,
    "AD01": 12, "AD02": 13, "AD03": 14, "AD04": 15, "AD05": 17, "AD06": 16,
    "AD07": 32, "AD08": 34, "AD09": 31, "AD10": 35, "AD11": 33, "AD12": 30,
    "AC01": 0, "AC02": 1, "AC03": 2, "AC04": 3, "AC05": 5, "AC06": 4,
    "AC07": 38, "AC08": 40, "AC09": 37, "AC10": 41, "AC11": 39, "BKSL": 42,
    "AB01": 6, "AB02": 7, "AB03": 8, "AB04": 9, "AB05": 11, "AB06": 45,
    "AB07": 46, "AB08": 43, "AB09": 47, "AB10": 44,
}
# The two keys that differ between ANSI and ISO keyboards. On ISO keyboards
# macOS reports the key left of "1" as code 10 and the extra key next to left
# Shift as code 50; on ANSI keyboards the key left of "1" is code 50.
ANSI_EXTRA = {"TLDE": [50, 10]}
ISO_EXTRA = {"TLDE": [10], "LSGT": [50]}

# Keys whose output never changes with modifiers.
SPECIAL_KEYS = {
    36: "\r", 48: "\t", 51: "\b", 52: "\x03", 53: "\x1b", 76: "\x03",
    71: "\x1b", 114: "\x05", 115: "\x01", 116: "\x0b", 117: "\x7f",
    119: "\x04", 121: "\x0c", 123: "\x1c", 124: "\x1d", 125: "\x1f",
    126: "\x1e",
    # keypad
    65: ".", 67: "*", 69: "+", 75: "/", 78: "-", 81: "=", 82: "0", 83: "1",
    84: "2", 85: "3", 86: "4", 87: "5", 88: "6", 89: "7", 91: "8", 92: "9",
}
FUNCTION_KEYS = [122, 120, 99, 118, 96, 97, 98, 100, 101, 109, 103, 111,
                 105, 107, 113, 106, 64, 79, 80, 90]
for _code in FUNCTION_KEYS:
    SPECIAL_KEYS[_code] = "\x10"
SPACE_CODE = 49

# Control characters for Ctrl+key, as in Apple's U.S. layout.
CONTROL_PUNCT = {"[": "\x1b", "\\": "\x1c", "]": "\x1d", "6": "\x1e", "-": "\x1f"}


def load_keysyms(path):
    table = {}
    pat = re.compile(r"#define XK_(\w+)\s+0x([0-9a-fA-F]+)\s*(?:/\*\s*(?:\(?U\+([0-9A-Fa-f]+))?)?")
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        m = pat.match(line)
        if not m:
            continue
        name, value, uni = m.group(1), int(m.group(2), 16), m.group(3)
        if uni:
            table[name] = chr(int(uni, 16))
        elif 0x20 <= value <= 0x7e or 0xa0 <= value <= 0xff:
            table[name] = chr(value)
        elif 0x1000000 <= value <= 0x110ffff:
            table[name] = chr(value - 0x1000000)
    return table


def keysym_char(name, keysyms):
    """Unicode text for a non-dead keysym name, or None."""
    if name in keysyms:
        return keysyms[name]
    m = re.fullmatch(r"U([0-9A-Fa-f]{2,6})", name)
    if m:
        return chr(int(m.group(1), 16))
    if len(name) == 1:
        return name
    return None


def parse_symbols_block(text, variant):
    m = re.search(r'xkb_symbols\s+"%s"\s*\{(.*?)\n\};' % re.escape(variant), text, re.S)
    if not m:
        sys.exit(f"variant {variant!r} not found")
    keys = {}
    for km in re.finditer(r"key\s+<(\w+)>\s*\{\s*\[([^\]]*)\]", m.group(1)):
        keys[km.group(1)] = [s.strip() for s in km.group(2).split(",")]
    return keys


def load_altgr_intl(path):
    text = Path(path).read_text(encoding="utf-8")
    keys = parse_symbols_block(text, "intl")       # altgr-intl includes us(intl)
    keys.update(parse_symbols_block(text, "altgr-intl"))
    for name, syms in keys.items():
        while len(syms) < 4:                       # missing levels fall back like xkb
            syms.append(syms[len(syms) - 2])
    return keys


def load_compose(path, keysyms, dead_keys, chars):
    """Dead-key sequences from Compose whose keys all exist on this layout."""
    seqs = {}
    line_re = re.compile(r'^((?:<\w+>\s*)+):\s*"((?:\\.|[^"\\])*)"')
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        m = line_re.match(line)
        if not m:
            continue
        syms = re.findall(r"<(\w+)>", m.group(1))
        if not syms[0].startswith("dead_"):
            continue
        if any(not s.startswith("dead_") for s in syms[:-1]):
            continue
        if any(s not in dead_keys if s.startswith("dead_") else keysym_char(s, keysyms) not in chars
               for s in syms):
            continue
        result = re.sub(r"\\(.)", r"\1", m.group(2))
        seqs.setdefault(tuple(syms), result)       # first definition wins, like libX11
    return seqs


def esc(s):
    out = []
    for ch in s:
        cat = unicodedata.category(ch)
        if ch in '&<>"\'' or cat[0] in "CMZ" and ch != " ":
            out.append("&#x%04X;" % ord(ch))
        else:
            out.append(ch)
    return "".join(out)


def build(data_dir, out_path):
    data_dir = Path(data_dir)
    keysyms = load_keysyms(data_dir / "keysymdef.h")
    xkb = load_altgr_intl(data_dir / "us")

    # Levels: 0 base, 1 shift, 2 AltGr (Option), 3 AltGr+Shift
    def sym_out(sym):
        if sym.startswith("dead_"):
            return ("dead", sym)
        ch = keysym_char(sym, keysyms)
        if ch is None:
            sys.exit(f"unknown keysym {sym}")
        return ("char", ch)

    levels = {name: [sym_out(s) for s in syms[:4]] for name, syms in xkb.items()}
    levels["SPCE"] = [("char", " ")] * 4

    outs = {o for lv in levels.values() for o in lv}
    compose = load_compose(data_dir / "Compose.pre", keysyms,
                           {v for k, v in outs if k == "dead"}, {v for k, v in outs if k == "char"})

    # Character produced by each non-dead keysym, to match compose entries to key output.
    def seq_key(sym):
        return ("dead", sym) if sym.startswith("dead_") else ("char", keysym_char(sym, keysyms))

    # Trie of dead-key states.
    def state_name(dead_syms):
        return "-".join(s[len("dead_"):] for s in dead_syms)

    states = set()
    # (state, ("char", c) | ("dead", sym)) -> ("output", text) | ("next", state)
    transitions = {}
    for seq, result in compose.items():
        for i in range(1, len(seq)):
            states.add(seq[:i])
    for seq, result in compose.items():
        prefix, last = seq[:-1], seq_key(seq[-1])
        if seq in states:
            continue                               # longer sequences take precedence
        transitions[(state_name(prefix), last)] = ("output", result)
    for st in states:
        if len(st) > 1:
            transitions[(state_name(st[:-1]), ("dead", st[-1]))] = ("next", state_name(st))
    state_names = sorted(state_name(s) for s in states if len(s) == 1) + \
        sorted(state_name(s) for s in states if len(s) > 1)

    def spacing(dead):
        txt = compose.get((dead, dead)) or compose.get((dead, "space")) or ""
        if txt and unicodedata.category(txt[0]) == "Mn":
            txt = " " + txt
        return txt

    terminators = {}
    for st in states:
        terminators[state_name(st)] = "".join(spacing(d) for d in st)

    used_dead = sorted({o[1] for lv in levels.values() for o in lv if o[0] == "dead"})
    missing = [d for d in used_dead if (d,) not in states]
    if missing:
        sys.exit(f"dead keys without compose data: {missing}")

    # Actions: one per dead key, and one per character that composes in some state.
    actions = {}
    for (st, trig), res in transitions.items():
        actions.setdefault(trig, []).append((st, res))

    def action_id(out):
        kind, val = out
        if kind == "dead":
            return "dead_" + val[len("dead_"):]
        return "c%04X" % ord(val) if len(val) == 1 else "s" + "_".join("%04X" % ord(c) for c in val)

    def key_xml(code, out, use_actions=True):
        kind, val = out
        if use_actions and (kind == "dead" or out in actions):
            return f'<key code="{code}" action="{action_id(out)}"/>'
        if kind == "dead":
            val = spacing(val)
        return f'<key code="{code}" output="{esc(val)}"/>'

    def caps(out):
        return ("char", out[1].upper()) if out[0] == "char" and len(out[1].upper()) == 1 else out

    def control(out):
        if out[0] != "char":
            return out
        c = out[1]
        if "a" <= c <= "z":
            return ("char", chr(ord(c) - 0x60))
        return ("char", CONTROL_PUNCT.get(c, c))

    def caps_altgr(lv):
        l3, l4 = lv[2], lv[3]
        if l3[0] == l4[0] == "char" and l3[1] != l4[1] and l3[1].upper() == l4[1]:
            return l4
        return l3

    # keyMap index -> (modifiers, function(levels) -> output, use_actions)
    maps = [
        ("",                                   lambda lv: lv[0], True),
        ("anyShift caps?",                     lambda lv: lv[1], True),
        ("caps",                               lambda lv: caps(lv[0]), True),
        ("anyOption",                          lambda lv: lv[2], True),
        ("anyShift caps? anyOption",           lambda lv: lv[3], True),
        ("caps anyOption",                     caps_altgr, True),
        ("command caps? anyOption?",           lambda lv: lv[0], False),
        ("anyShift command caps? anyOption?",  lambda lv: lv[1], False),
        ("anyShift? caps? anyOption? command? anyControl", lambda lv: control(lv[0]), False),
    ]

    def keymap_xml(index, func, use_actions, key_codes):
        lines = [f'\t\t<keyMap index="{index}">']
        entries = []
        for name, codes in key_codes.items():
            for code in codes:
                out = func(levels[name])
                if not use_actions and out[0] == "dead":
                    out = ("char", spacing(out[1]))
                entries.append((code, key_xml(code, out, use_actions)))
        for code, ch in SPECIAL_KEYS.items():
            entries.append((code, f'<key code="{code}" output="{esc(ch)}"/>'))
        for _, x in sorted(entries):
            lines.append("\t\t\t" + x)
        lines.append("\t\t</keyMap>")
        return lines

    ansi_codes = {n: [c] for n, c in XKB_TO_MAC.items()}
    ansi_codes.update(ANSI_EXTRA)
    ansi_codes["SPCE"] = [SPACE_CODE]
    iso_codes = {n: [c] for n, c in XKB_TO_MAC.items()}
    iso_codes.update(ISO_EXTRA)
    iso_codes["SPCE"] = [SPACE_CODE]

    # keyboard-type ranges (from KBGetLayoutType on macOS) that are ISO
    iso_types = {4, 5, 7, 9, 13, 17, 20, 25, 29, 196, 199, 203, 205} | set(range(32, 192, 3))
    ranges = []
    for t in range(256):
        ms = "iso" if t in iso_types else "ansi"
        if ranges and ranges[-1][2] == ms and ranges[-1][1] == t - 1:
            ranges[-1][1] = t
        else:
            ranges.append([t, t, ms])

    maxout = max([len(t) for t in terminators.values()] + [len(r) for r in compose.values()])
    x = ['<?xml version="1.1" encoding="UTF-8"?>',
         '<!DOCTYPE keyboard SYSTEM "file://localhost/System/Library/DTDs/KeyboardLayout.dtd">',
         "<!-- Generated by make_keylayout.py from xkeyboard-config us(altgr-intl) and libX11 en_US.UTF-8 Compose -->",
         f'<keyboard group="126" id="{LAYOUT_ID}" name="{LAYOUT_NAME}" maxout="{maxout}">',
         "\t<layouts>"]
    for first, last, ms in ranges:
        x.append(f'\t\t<layout first="{first}" last="{last}" mapSet="{ms}" modifiers="mods"/>')
    x += ["\t</layouts>", '\t<modifierMap id="mods" defaultIndex="0">']
    for i, (mods, _, _) in enumerate(maps):
        x += [f'\t\t<keyMapSelect mapIndex="{i}">', f'\t\t\t<modifier keys="{mods}"/>', "\t\t</keyMapSelect>"]
    x += ["\t</modifierMap>", '\t<keyMapSet id="ansi">']
    for i, (_, func, ua) in enumerate(maps):
        x += keymap_xml(i, func, ua, ansi_codes)
    x += ["\t</keyMapSet>", '\t<keyMapSet id="iso">']
    for i, (_, func, ua) in enumerate(maps):
        x += keymap_xml(i, func, ua, iso_codes)
    x += ["\t</keyMapSet>", "\t<actions>"]

    for trig in sorted(actions, key=lambda o: (o[0] != "dead", action_id(o))):
        x.append(f'\t\t<action id="{action_id(trig)}">')
        if trig[0] == "dead":
            x.append(f'\t\t\t<when state="none" next="{trig[1][len("dead_"):]}"/>')
        else:
            x.append(f'\t\t\t<when state="none" output="{esc(trig[1])}"/>')
        for st, (kind, val) in sorted(actions[trig], key=lambda r: (r[0].count("-"), r[0])):
            if kind == "next":
                x.append(f'\t\t\t<when state="{st}" next="{val}"/>')
            else:
                x.append(f'\t\t\t<when state="{st}" output="{esc(val)}"/>')
        x.append("\t\t</action>")
    x += ["\t</actions>", "\t<terminators>"]
    for st in state_names:
        x.append(f'\t\t<when state="{st}" output="{esc(terminators[st])}"/>')
    x += ["\t</terminators>", "</keyboard>", ""]

    Path(out_path).write_text("\n".join(x), encoding="utf-8")
    print(f"wrote {out_path}: {len(state_names)} dead-key states, "
          f"{sum(len(v) for v in actions.values())} compose transitions, "
          f"{len(compose)} compose sequences used")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    build(sys.argv[1], sys.argv[2])
