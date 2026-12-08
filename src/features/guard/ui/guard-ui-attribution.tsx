import { Linking, Pressable, Text, View } from 'react-native'

import type { Attribution } from '../data-access/guard-proxy'

const FALLBACK: Attribution = {
  onchain: 'On-chain data provided by GeckoTerminal',
  onchain_url: 'https://www.geckoterminal.com',
  text: 'Powered by Coingecko API',
  url: 'https://www.coingecko.com/en/api',
}

export function GuardUiAttribution({ attribution }: { attribution?: Attribution }) {
  const a = attribution ?? FALLBACK
  return (
    <View className="gap-1 py-2">
      <Pressable accessibilityRole="link" onPress={() => void Linking.openURL(a.url)}>
        <Text className="text-xs text-neutral-500 underline">{a.text}</Text>
      </Pressable>
      <Pressable accessibilityRole="link" onPress={() => void Linking.openURL(a.onchain_url)}>
        <Text className="text-xs text-neutral-500 underline">{a.onchain}</Text>
      </Pressable>
      <Text className="text-xs text-neutral-500">
        Signals, alerts and their track records are Holdguard&apos;s own measurements, not Coingecko fields.
      </Text>
    </View>
  )
}
