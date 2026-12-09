#!/bin/bash
# Emulator steps shared by both workflows: test wallet, the app, the flow, and evidence on failure.
set -u
mkdir -p e2e/out
npx -y solana-mobile@latest device install fakewallet
adb install -r apk/android/app/build/outputs/apk/release/app-release.apk
adb logcat -c
collect() {
  # Maestro's screenshot location differs between versions; gather the flow's numbered shots wherever they landed.
  find . "$HOME/.maestro" -name '0[0-9]-*.png' -not -path './e2e/out/*' -exec cp {} e2e/out/ \; 2>/dev/null
}
if maestro test e2e/connect-and-arm.yaml e2e/sample.yaml --format junit --output e2e/out/report.xml; then
  adb logcat -d > e2e/out/logcat.txt
  collect
  exit 0
fi
adb exec-out screencap -p > e2e/out/failure.png
adb exec-out uiautomator dump /dev/tty > e2e/out/failure.xml
adb logcat -d > e2e/out/logcat.txt
collect
exit 1
