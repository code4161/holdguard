import { useQuery } from '@tanstack/react-query'
import { Card } from 'heroui-native/card'
import { Chip } from 'heroui-native/chip'
import { ActivityIndicator, Text, View } from 'react-native'

import { ShellUiPage } from '@/features/shell/ui/shell-ui-page'

import { fetchChecks, type SignalState } from './data-access/guard-proxy'
import { GuardUiAttribution } from './ui/guard-ui-attribution'
import { GuardUiSell } from './ui/guard-ui-sell'
import { liveRisks } from './ui/guard-ui-token-card'

function lead(minutes: number) {
  if (minutes < 90) return `${Math.round(minutes)} minutes`
  const h = Math.round(minutes / 60)
  return h === 1 ? 'about an hour' : `about ${h} hours`
}

function pct(n: number) {
  return `${Math.round(n * 100)}%`
}

function RecordLine({ name, s }: { name: string; s: SignalState }) {
  const r = s.record
  if (!r) return <Text className="text-sm text-neutral-500">No measured record.</Text>
  return (
    <View className="gap-1">
      <Text className="text-sm text-neutral-700 dark:text-neutral-200">
        On {r.collapsed} Solana tokens that collapsed, this alert fired in time on {pct(r.catch_rate)}
        {r.median_lead_min !== null ? `, a median of ${lead(r.median_lead_min)} before the collapse` : ''}.
      </Text>
      <Text className="text-sm text-neutral-700 dark:text-neutral-200">
        {pct(r.false_share)} of its firings were false alarms.
        {r.median_kept_x !== null
          ? ` Selling on the alert kept a median ${r.median_kept_x.toFixed(1)}x the value of selling at the collapse.`
          : ''}
      </Text>
      <Text className="text-xs text-neutral-500">
        {name === 'baseline'
          ? 'This is the plain price alert every other alert is measured against.'
          : r.passes
            ? 'Beat the plain price alert on held-out tokens.'
            : 'Did not beat the plain price alert on held-out tokens; shown so you can judge it.'}
      </Text>
    </View>
  )
}

export function GuardFeatureDetail({ mint }: { mint: string }) {
  const q = useQuery({ queryFn: () => fetchChecks([mint]), queryKey: ['guard-check', mint], staleTime: 60 * 1000 })
  const t = q.data?.tokens[0]
  return (
    <ShellUiPage>
      {q.isLoading ? <ActivityIndicator /> : null}
      {q.isError ? <Text className="text-neutral-500">Check unavailable: {String(q.error)}</Text> : null}
      {t ? (
        <View className="gap-4">
          <Card className="w-full p-4">
            <Card.Body className="gap-2">
              <Card.Title className="text-xl font-bold">{t.name ?? t.symbol ?? mint}</Card.Title>
              <Text className="font-mono text-xs text-neutral-500">{mint}</Text>
              {t.pool ? (
                <Text className="text-sm text-neutral-600 dark:text-neutral-300">
                  Main pool {t.pool.name}: liquidity $
                  {Number(t.pool.reserve_usd ?? 0).toLocaleString(undefined, { maximumFractionDigits: 0 })}, 24h volume
                  ${Number(t.pool.volume_24h_usd ?? 0).toLocaleString(undefined, { maximumFractionDigits: 0 })}
                </Text>
              ) : null}
            </Card.Body>
          </Card>
          <GuardUiSell mint={mint} />
          {Object.entries(t.signals ?? {}).map(([name, s]) => (
            <Card className="w-full p-4" key={name}>
              <Card.Body className="gap-2">
                <View className="flex-row items-center justify-between gap-2">
                  <Card.Title className="flex-1 text-base font-bold">{s.label ?? name}</Card.Title>
                  <Chip color={s.firing ? 'danger' : 'success'} size="sm" variant="soft">
                    {s.firing ? 'Firing now' : 'Quiet'}
                  </Chip>
                </View>
                <RecordLine name={name} s={s} />
              </Card.Body>
            </Card>
          ))}
          {liveRisks(t).length > 0 ? (
            <Card className="w-full p-4">
              <Card.Body className="gap-1">
                <Card.Title className="text-base font-bold">Live checks</Card.Title>
                {liveRisks(t).map((r) => (
                  <Text className="text-sm text-neutral-700 dark:text-neutral-200" key={r}>
                    {r}. Coingecko reports this today; it has no history, so Holdguard cannot measure how often it
                    preceded a collapse.
                  </Text>
                ))}
              </Card.Body>
            </Card>
          ) : null}
          <GuardUiAttribution attribution={q.data?.attribution} />
        </View>
      ) : null}
    </ShellUiPage>
  )
}
