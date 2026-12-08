// index.js
import './polyfill'
// The background check must be defined before the app mounts, so a headless run can find it.
import './src/features/guard/data-access/guard-background'
import 'expo-router/entry'
