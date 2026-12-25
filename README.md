# macOS enhancements

Two keyboard tweaks that make a Mac type more like Linux:

- **US International with AltGr dead keys**, a layout that behaves like Linux's
  "English (intl., with AltGr dead keys)".
- **Right ⌘ and right ⌥ swapped**, so AltGr is the first key to the right of the
  space bar.

## Install

```bash
brew install waagbo/tap/macos-enhancements
```

It installs for your user only and doesn't ask for a password. The right ⌘
and ⌥ keys swap straight away and at every login. The layout needs turning on once:

1. Open System Settings → Keyboard → Text Input → Input Sources → Edit… → **+**.
2. Search for "AltGr" (it is listed under Others) and add
   **US International AltGr Dead Keys**.

If it isn't listed, log out and back in.

## Remove

```bash
brew uninstall macos-enhancements
```

Switch to another input source first if you are using the layout.

## The layout

- Plain US layout with no dead keys: `'`, `"`, `` ` ``, `~` and `^` type immediately.
- Option acts as AltGr. Both Option keys do: macOS layouts can't tell left from right.
- `⌥q` ä, `⌥w` å, `⌥e` é, `⌥l` ø, `⌥z` æ, `⌥s` ß, `⌥n` ñ, `⌥,` ç, `⌥5` €, …
- Dead keys on AltGr: `⌥'` acute, `⌥⇧'` diaeresis, `` ⌥` `` grave, `` ⌥⇧` `` tilde,
  `⌥6` circumflex, `⌥⇧.` caron, `⌥⇧3` macron, `⌥⇧5` cedilla, `⌥8` ogonek, `⌥.` dot above, …
  They include accent + space for the plain character and stacked accents like ấ.
- On ISO keyboards the key left of 1 gives `` ` ~ `` and the key next to left
  Shift gives `\ |`, as on Linux.
- If a dead key is followed by a key it can't combine with, both characters are
  typed (for example `´x`). This is the macOS convention; Linux drops the sequence.

## The right ⌘ and ⌥ keys

A login agent swaps them with Apple's `hidutil`. macOS keeps a single list of
these remaps, so installing this replaces any others you have set with `hidutil`.

## Without Homebrew

Clone the repository and run `./setup.sh install` or `./setup.sh uninstall`.

## Rebuild the layout

`keyboard/make_keylayout.py` generates the layout from the Linux sources:

```bash
mkdir -p /tmp/xkbdata
curl -fsSL -o /tmp/xkbdata/us https://gitlab.freedesktop.org/xkeyboard-config/xkeyboard-config/-/raw/master/symbols/us
curl -fsSL -o /tmp/xkbdata/Compose.pre https://gitlab.freedesktop.org/xorg/lib/libx11/-/raw/master/nls/en_US.UTF-8/Compose.pre
curl -fsSL -o /tmp/xkbdata/keysymdef.h https://gitlab.freedesktop.org/xorg/proto/xorgproto/-/raw/master/include/X11/keysymdef.h
python3 keyboard/make_keylayout.py /tmp/xkbdata keyboard/US-Intl-AltGr-Dead-Keys.keylayout
```

## Credits

The key assignments come from
[xkeyboard-config](https://gitlab.freedesktop.org/xkeyboard-config/xkeyboard-config)
and the dead-key combinations from
[libX11](https://gitlab.freedesktop.org/xorg/lib/libx11). See the `COPYING` file in
each project for its copyright notices and licence.
