#!/bin/bash
# Emulator steps shared by both workflows: test wallet, the app, the flow, and evidence on failure.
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
record_stop() {
  adb shell pkill -INT screenrecord 2>/dev/null
  sleep 3
  adb pull /sdcard/demo-raw.mp4 e2e/out/demo-raw.mp4 >/dev/null 2>&1
}
# The demo video is cut from this recording of the real flows (screenrecord stops itself at 180 seconds).
adb shell screenrecord --bit-rate 8000000 --time-limit 180 /sdcard/demo-raw.mp4 &
if maestro test e2e/connect-and-arm.yaml e2e/sample.yaml --format junit --output e2e/out/report.xml; then
  record_stop
  adb logcat -d > e2e/out/logcat.txt
  collect
  exit 0
fi
record_stop
adb exec-out screencap -p > e2e/out/failure.png
adb exec-out uiautomator dump /dev/tty > e2e/out/failure.xml
adb logcat -d > e2e/out/logcat.txt
collect
exit 1
