// Signs the release APK with the permanent Holdguard key when CI provides it (HOLDGUARD_KEYSTORE_PATH and
// HOLDGUARD_KEYSTORE_PASSWORD); without them the release keeps Expo's debug signing, so local builds still work.
const { withAppBuildGradle } = require('expo/config-plugins')

const SIGNING = `
        release {
            if (System.getenv('HOLDGUARD_KEYSTORE_PATH')) {
                storeFile file(System.getenv('HOLDGUARD_KEYSTORE_PATH'))
                storePassword System.getenv('HOLDGUARD_KEYSTORE_PASSWORD')
                keyAlias 'holdguard'
                keyPassword System.getenv('HOLDGUARD_KEYSTORE_PASSWORD')
            }
        }`

module.exports = function withReleaseSigning(config) {
  return withAppBuildGradle(config, (cfg) => {
    let g = cfg.modResults.contents
    if (!g.includes("System.getenv('HOLDGUARD_KEYSTORE_PATH')")) {
      g = g.replace(/signingConfigs\s*\{/, (m) => m + SIGNING)
      g = g.replace(
        /(buildTypes\s*\{[\s\S]*?release\s*\{[\s\S]*?)signingConfig signingConfigs\.debug/,
        "$1signingConfig System.getenv('HOLDGUARD_KEYSTORE_PATH') ? signingConfigs.release : signingConfigs.debug",
      )
    }
    cfg.modResults.contents = g
    return cfg
  })
}
