#!/bin/bash
# Emulator steps shared by both workflows: test wallet, the app, each flow recorded on its own, evidence on failure.
set -u
mkdir -p e2e/out
npx -y solana-mobile@latest device install fakewallet
adb install -r apk/android/app/build/outputs/apk/release/app-release.apk
# A slow software-rendered emulator raises system not-responding dialogs over the app; hide them in CI.
adb shell settings put global hide_error_dialogs 1
adb logcat -c

collect() {
  # Maestro's screenshot location differs between versions; gather the flow's numbered shots wherever they landed.
  find . "$HOME/.maestro" -name '0[0-9]-*.png' -not -path './e2e/out/*' -exec cp {} e2e/out/ \; 2>/dev/null
}

# screenrecord stops itself at 180 seconds, so each flow gets its own recording for the demo video.
flow() {
  local name="$1"
  adb shell screenrecord --bit-rate 8000000 --time-limit 180 "/sdcard/demo-$name.mp4" &
  maestro test "e2e/$name.yaml" --format junit --output "e2e/out/report-$name.xml"
  local rc=$?
  adb shell pkill -INT screenrecord 2>/dev/null
  sleep 3
  adb pull "/sdcard/demo-$name.mp4" "e2e/out/demo-$name.mp4" >/dev/null 2>&1
  return $rc
}

if flow connect-and-arm && flow sample; then
  adb logcat -d > e2e/out/logcat.txt
  collect
  exit 0
fi
adb exec-out screencap -p > e2e/out/failure.png
adb exec-out uiautomator dump /dev/tty > e2e/out/failure.xml
adb logcat -d > e2e/out/logcat.txt
collect
exit 1
