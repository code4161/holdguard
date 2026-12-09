import { useMutation } from '@tanstack/react-query'
import { useMobileWallet } from '@wallet-ui/react-native-kit'
import { Button } from 'heroui-native/button'
import { Card } from 'heroui-native/card'
import { useEffect, useState } from 'react'
import { Linking, Text } from 'react-native'

import { useAppCluster } from '@/features/cluster/data-access/cluster-provider'
import { useWalletSignIn } from '@/features/wallet/data-access/use-wallet-sign-in'

import { armGuard, disarmGuard, notificationsAllowed, runGuardCheck } from '../data-access/guard-background'
import { guardStore } from '../data-access/guard-store'
import { plainError } from '../data-access/plain-error'

export function GuardUiArm() {
  const { account, signIn } = useMobileWallet()
  const { cluster } = useAppCluster()
  const [armed, setArmed] = useState(guardStore.getArmedOwner())
  const [note, setNote] = useState<string | null>(null)
  const [allowed, setAllowed] = useState(true)
  useEffect(() => {
    void notificationsAllowed().then(setAllowed)
  }, [armed, note])
  const signInMutation = useWalletSignIn({ account: account!, cluster: cluster.id, signIn })
  const arm = useMutation({
    mutationFn: async () => {
      await signInMutation.mutateAsync('Arm Holdguard alerts for the tokens in this wallet.')
      const granted = await armGuard(account!.address)
      setArmed(account!.address)
      setAllowed(granted)
      setNote(granted ? 'Armed. Android runs the check about every 15 minutes.' : null)
    },
  })
  const check = useMutation({
    mutationFn: runGuardCheck,
    onSuccess: (n) => setNote(n === 0 ? 'Checked: no new alert.' : n === 1 ? '1 new alert sent.' : `${n} new alerts sent.`),
  })

  if (!account) return null
  const isArmed = armed === account.address
  return (
    <Card className="w-full p-4">
      <Card.Body className="gap-2">
        <Card.Title className="text-base font-bold">{isArmed ? 'Alerts armed' : 'Arm alerts'}</Card.Title>
        <Text className="text-sm text-neutral-600 dark:text-neutral-300">
          {isArmed
            ? 'Holdguard checks this wallet in the background and notifies you when a measured alert fires.'
            : 'Sign once with your wallet to arm background alerts for this wallet.'}
        </Text>
        {isArmed ? (
          <>
            <Button isDisabled={check.isPending} onPress={() => check.mutate()} variant="outline">
              <Button.Label>{check.isPending ? 'Checking...' : 'Check now'}</Button.Label>
            </Button>
            <Button
              onPress={() => {
                void disarmGuard()
                setArmed(null)
                setNote('Disarmed.')
              }}
              variant="ghost"
            >
              <Button.Label>Disarm</Button.Label>
            </Button>
          </>
        ) : (
          <Button isDisabled={arm.isPending} onPress={() => arm.mutate()}>
            <Button.Label>{arm.isPending ? 'Waiting for your wallet...' : 'Sign and arm'}</Button.Label>
          </Button>
        )}
        {isArmed && !allowed ? (
          <>
            <Text className="text-sm text-danger">Notifications are off, so alerts cannot reach you.</Text>
            <Button onPress={() => void Linking.openSettings()} variant="secondary">
              <Button.Label>Turn on notifications</Button.Label>
            </Button>
          </>
        ) : null}
        {note ? <Text className="text-sm text-neutral-500">{note}</Text> : null}
        {arm.isError ? <Text className="text-sm text-neutral-500">Not armed. {plainError(arm.error)}</Text> : null}
        {check.isError ? <Text className="text-sm text-neutral-500">Check failed. {plainError(check.error)}</Text> : null}
      </Card.Body>
    </Card>
  )
}
