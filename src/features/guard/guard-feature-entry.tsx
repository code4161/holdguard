import { address, isAddress, type Address } from '@solana/kit'
import { useMobileWallet } from '@wallet-ui/react-native-kit'
import { useRouter } from 'expo-router'
import { Button } from 'heroui-native/button'
import { Card } from 'heroui-native/card'
import { Input } from 'heroui-native/input'
import * as Notifications from 'expo-notifications'
import { useEffect, useState } from 'react'
import { ActivityIndicator, Text, View } from 'react-native'

import { ShellUiPage } from '@/features/shell/ui/shell-ui-page'
import { WalletUiConnectButton } from '@/features/wallet/ui/wallet-ui-connect-button'

import { useGuardChecks } from './data-access/use-guard-checks'
import { useHoldings } from './data-access/use-holdings'
import { GuardUiArm } from './ui/guard-ui-arm'
import { GuardUiAttribution } from './ui/guard-ui-attribution'
import { GuardUiTokenCard } from './ui/guard-ui-token-card'

export function GuardFeatureEntry() {
  const { account, connect } = useMobileWallet()
  const [watchText, setWatchText] = useState('')
  const [watched, setWatched] = useState<Address | null>(null)
  const owner: Address | null = account?.address ?? watched
  const holdings = useHoldings(owner)
  const mints = (holdings.data ?? []).map((h) => h.mint)
  const checks = useGuardChecks(mints)
  const router = useRouter()
  const tapped = Notifications.useLastNotificationResponse()
  useEffect(() => {
    const url = tapped?.notification.request.content.data?.url
    if (typeof url === 'string' && url.startsWith('/guard/')) router.push(url as `/guard/${string}`)
  }, [tapped, router])

  return (
    <ShellUiPage>
      {!owner ? (
        <Card className="w-full gap-3 p-4">
          <Card.Body className="gap-3">
            <Card.Title className="text-xl font-bold">Guard what you hold</Card.Title>
            <Text className="text-base text-neutral-600 dark:text-neutral-300">
              Connect your wallet and Holdguard watches every token in it. An alert fires only on a signal measured
              against Solana tokens that collapsed, and each alert shows how often that signal was right.
            </Text>
            <WalletUiConnectButton connect={connect} size="lg">
              Connect Wallet
            </WalletUiConnectButton>
            <Text className="text-sm text-neutral-500">Or watch any wallet address without connecting:</Text>
            <Input autoCapitalize="none" onChangeText={setWatchText} placeholder="Wallet address" value={watchText} />
            <Button
              isDisabled={!isAddress(watchText.trim())}
              onPress={() => setWatched(address(watchText.trim()))}
              variant="outline"
            >
              <Button.Label>Watch address</Button.Label>
            </Button>
          </Card.Body>
        </Card>
      ) : (
        <View className="gap-4">
          <GuardUiArm />
          {holdings.isLoading || checks.isLoading ? <ActivityIndicator /> : null}
          {holdings.isError ? <Text className="text-neutral-500">Could not read holdings from Solana.</Text> : null}
          {checks.isError ? <Text className="text-neutral-500">Checks unavailable: {String(checks.error)}</Text> : null}
          {holdings.data && holdings.data.length === 0 ? (
            <Text className="text-neutral-500">This wallet holds no SPL tokens on mainnet.</Text>
          ) : null}
          {(checks.data?.tokens ?? []).map((t) => (
            <GuardUiTokenCard check={t} key={t.mint} onPress={() => router.push(`/guard/${t.mint}`)} />
          ))}
          {!account && watched ? (
            <Button onPress={() => setWatched(null)} variant="ghost">
              <Button.Label>Stop watching this address</Button.Label>
            </Button>
          ) : null}
          <GuardUiAttribution attribution={checks.data?.attribution} />
        </View>
      )}
    </ShellUiPage>
  )
}
