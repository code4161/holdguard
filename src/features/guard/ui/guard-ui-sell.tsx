import type { Address } from '@solana/kit'
import { useMutation, useQuery } from '@tanstack/react-query'
import { useMobileWallet } from '@wallet-ui/react-native-kit'
import { Button } from 'heroui-native/button'
import { Card } from 'heroui-native/card'
import { Linking, Text } from 'react-native'

import { executeSell, getSellOrder } from '../data-access/jupiter-sell'
import { plainError } from '../data-access/plain-error'
import { useHoldings } from '../data-access/use-holdings'

export function GuardUiSell({ mint }: { mint: string }) {
  const { account, signTransaction } = useMobileWallet()
  const holdings = useHoldings((account?.address as Address | undefined) ?? null)
  const holding = holdings.data?.find((h) => h.mint === mint)
  const order = useQuery({
    enabled: !!account && !!holding,
    queryFn: () => getSellOrder(mint, holding!.amount, account!.address),
    queryKey: ['sell-order', mint, holding?.amount, account?.address],
    staleTime: 20 * 1000,
  })
  const sell = useMutation({ mutationFn: () => executeSell(order.data!, (tx) => signTransaction(tx)) })

  if (!account || !holding) return null
  const sol = order.data ? Number(order.data.outAmount) / 1e9 : null
  return (
    <Card className="w-full p-4">
      <Card.Body className="gap-2">
        <Card.Title className="text-base font-bold">Sell to SOL</Card.Title>
        <Text className="text-sm text-neutral-600 dark:text-neutral-300">
          {order.isError
            ? `No quote from Jupiter. ${plainError(order.error)}`
            : sol !== null
              ? `Sell all ${holding.uiAmount.toLocaleString()} for about ${sol.toFixed(4)} SOL (Jupiter quote).`
              : 'Getting a quote from Jupiter...'}
        </Text>
        <Button
          isDisabled={!order.data || sell.isPending || sell.isSuccess}
          onPress={() => sell.mutate()}
          variant="danger"
        >
          <Button.Label>{sell.isPending ? 'Waiting for your wallet...' : 'Sell now'}</Button.Label>
        </Button>
        {sell.isError ? <Text className="text-sm text-neutral-500">Not sold. {plainError(sell.error)}</Text> : null}
        {sell.data ? (
          <Text
            className="text-sm text-blue-600 underline"
            onPress={() => void Linking.openURL(`https://solscan.io/tx/${sell.data.signature}`)}
          >
            Sold ({sell.data.status}). View the transaction.
          </Text>
        ) : null}
      </Card.Body>
    </Card>
  )
}
