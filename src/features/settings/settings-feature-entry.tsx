import Constants from 'expo-constants'
import { Text, View } from 'react-native'

import { ShellUiPage } from '@/features/shell/ui/shell-ui-page'
import { ShellUiThemeSwitcher } from '@/features/shell/ui/shell-ui-theme-switcher'

export function SettingsFeatureEntry() {
  const appName = Constants.expoConfig?.name ?? 'Holdguard'
  const appVersion = Constants.expoConfig?.version ?? ''

  return (
    <ShellUiPage contentClassName="flex-1 justify-between gap-0">
      <View className="gap-6">
        <ShellUiThemeSwitcher />
      </View>
      <Text className="w-full py-3 text-center text-muted">{`${appName} v${appVersion}`}</Text>
    </ShellUiPage>
  )
}
