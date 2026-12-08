#!/bin/bash
# Emulator steps shared by both workflows: test wallet, the app, the flow, and evidence on failure.
set -u
mkdir -p e2e/out
npx -y solana-mobile@latest device install fakewallet
adb install -r apk/android/app/build/outputs/apk/release/app-release.apk
adb logcat -c
if maestro test e2e/connect-and-arm.yaml --format junit --output e2e/out/report.xml; then
  adb logcat -d > e2e/out/logcat.txt
  exit 0
fi
adb exec-out screencap -p > e2e/out/failure.png
adb exec-out uiautomator dump /dev/tty > e2e/out/failure.xml
adb logcat -d > e2e/out/logcat.txt
exit 1
