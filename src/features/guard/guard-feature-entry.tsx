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

import { ensureGuardRegistered } from './data-access/guard-background'
import { fetchSample, type TokenCheck } from './data-access/guard-proxy'
import { plainError } from './data-access/plain-error'
import { useGuardChecks } from './data-access/use-guard-checks'
import { isRateLimited, useHoldings } from './data-access/use-holdings'
import { GuardUiArm } from './ui/guard-ui-arm'
import { GuardUiAttribution } from './ui/guard-ui-attribution'
import { GuardUiTokenCard } from './ui/guard-ui-token-card'

export function GuardFeatureEntry() {
  const { account, connect } = useMobileWallet()
  const [watchText, setWatchText] = useState('')
  const [watched, setWatched] = useState<Address | null>(null)
  const [sample, setSample] = useState<{ mints: string[]; source: string } | null>(null)
  const [sampleError, setSampleError] = useState<string | null>(null)
  const owner: Address | null = account?.address ?? watched
  const holdings = useHoldings(sample ? null : owner)
  const mints = sample ? sample.mints : (holdings.data ?? []).map((h) => h.mint)
  const showList = !!owner || !!sample
  const checks = useGuardChecks(mints)
  const router = useRouter()
  const tapped = Notifications.useLastNotificationResponse()
  useEffect(() => {
    void ensureGuardRegistered().catch(() => undefined)
  }, [])
  const tokens = [...(checks.data?.tokens ?? [])].sort((a, b) => firingCount(b) - firingCount(a))
  const alerted = tokens.filter((t) => firingCount(t) > 0).length
  useEffect(() => {
    const url = tapped?.notification.request.content.data?.url
    if (typeof url === 'string' && url.startsWith('/guard/')) router.push(url as `/guard/${string}`)
  }, [tapped, router])

  return (
    <ShellUiPage>
      {!showList ? (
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
            <Text className="text-sm text-neutral-500">No tokens to hand? See it work on live data:</Text>
            <Button
              onPress={() => {
                setSampleError(null)
                fetchSample()
                  .then(setSample)
                  .catch((e: unknown) => setSampleError(plainError(e)))
              }}
              variant="secondary"
            >
              <Button.Label>Try with live sample tokens</Button.Label>
            </Button>
            {sampleError ? <Text className="text-sm text-neutral-500">Sample unavailable: {sampleError}</Text> : null}
          </Card.Body>
        </Card>
      ) : (
        <View className="gap-4">
          {sample ? (
            <Card className="w-full p-4">
              <Card.Body className="gap-2">
                <Card.Title className="text-base font-bold">Live sample</Card.Title>
                <Text className="text-sm text-neutral-600 dark:text-neutral-300">{sample.source}.</Text>
                <Button onPress={() => setSample(null)} variant="ghost">
                  <Button.Label>Leave sample</Button.Label>
                </Button>
              </Card.Body>
            </Card>
          ) : (
            <GuardUiArm />
          )}
          {holdings.isLoading || checks.isLoading ? <ActivityIndicator /> : null}
          {holdings.isError ? (
            <View className="gap-2">
              <Text className="text-neutral-500">
                {isRateLimited(holdings.error)
                  ? "Solana's public server is busy right now. Try again in a minute."
                  : 'Could not read holdings from Solana.'}
              </Text>
              <Button onPress={() => holdings.refetch()} variant="ghost">
                <Button.Label>Try again</Button.Label>
              </Button>
            </View>
          ) : null}
          {checks.isError ? (
            <Text className="text-neutral-500">Checks unavailable. {plainError(checks.error)}</Text>
          ) : null}
          {tokens.length > 0 ? (
            <Text className={alerted > 0 ? 'text-lg font-bold text-danger' : 'text-lg font-bold text-success'}>
              {alerted > 0
                ? `${alerted} of ${tokens.length} ${tokens.length === 1 ? 'token has' : 'tokens have'} an alert firing`
                : `All ${tokens.length} ${tokens.length === 1 ? 'token is' : 'tokens are'} quiet`}
            </Text>
          ) : null}
          {!sample && holdings.data && holdings.data.length === 0 ? (
            <Text className="text-neutral-500">This wallet holds no SPL tokens on mainnet.</Text>
          ) : null}
          {tokens.map((t) => (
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

function firingCount(t: TokenCheck): number {
  return Object.values(t.signals ?? {}).filter((s) => s.firing).length
}
