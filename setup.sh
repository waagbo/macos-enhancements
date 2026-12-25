#!/bin/bash
# Installs or removes the keyboard layout and the right Command/Option swap for
# the current user. Homebrew runs this; it also works on its own. Needs no sudo.
set -euo pipefail

source_dir="$(cd "$(dirname "$0")" && pwd)/keyboard"
layout="US-Intl-AltGr-Dead-Keys.keylayout"
label="com.waagbo.macos-enhancements.right-command"
layout_path="$HOME/Library/Keyboard Layouts/$layout"
agent_path="$HOME/Library/LaunchAgents/$label.plist"
domain="gui/$(id -u)"

stop_agent() {
  launchctl bootout "$domain/$label" 2>/dev/null || return 0
  # bootout returns before launchd has let go of the label.
  for _ in 1 2 3 4 5 6 7 8 9 10; do
    launchctl print "$domain/$label" >/dev/null 2>&1 || return 0
    sleep 0.2
  done
}

# True if the only active remap is ours, so clearing it can't remove another.
only_our_remap() {
  local active
  active="$(hidutil property --get UserKeyMapping | awk '/HIDKeyboardModifierMapping/ {print $1 $3}' | sort -u)"
  [ "$active" = "HIDKeyboardModifierMappingDst30064771302;
HIDKeyboardModifierMappingDst30064771303;
HIDKeyboardModifierMappingSrc30064771302;
HIDKeyboardModifierMappingSrc30064771303;" ]
}

install_all() {
  mkdir -p "$(dirname "$layout_path")" "$(dirname "$agent_path")"
  stop_agent
  cp "$source_dir/$layout" "$layout_path"
  cp "$source_dir/$label.plist" "$agent_path"
  chmod 644 "$layout_path" "$agent_path"
  # Homebrew quarantines downloads, and launchd refuses a quarantined agent.
  xattr -d com.apple.quarantine "$layout_path" "$agent_path" 2>/dev/null || true

  if launchctl print "$domain" >/dev/null 2>&1; then
    launchctl bootstrap "$domain" "$agent_path"
  else
    echo "You aren't logged in to the desktop; the key swap will start when you are."
  fi
}

uninstall_all() {
  stop_agent
  rm -f "$agent_path" "$layout_path"
  if only_our_remap; then
    hidutil property --set '{"UserKeyMapping":[]}' >/dev/null
  fi
}

case "${1:-}" in
  install) install_all ;;
  uninstall) uninstall_all ;;
  *) echo "Usage: $0 install|uninstall" >&2; exit 64 ;;
esac
