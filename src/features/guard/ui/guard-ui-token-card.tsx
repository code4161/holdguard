import { Card } from 'heroui-native/card'
import { Chip } from 'heroui-native/chip'
import { Pressable, Text, View } from 'react-native'

import type { TokenCheck } from '../data-access/guard-proxy'

function usd(v?: string | null) {
  if (v === undefined || v === null) return 'n/a'
  const n = Number(v)
  if (!isFinite(n)) return 'n/a'
  return n >= 1 ? `$${n.toLocaleString(undefined, { maximumFractionDigits: 2 })}` : `$${n.toPrecision(3)}`
}

export function liveRisks(t: TokenCheck): string[] {
  const out: string[] = []
  if (t.live?.mint_authority_active) out.push('Mint authority still active')
  if (t.live?.freeze_authority_active) out.push('Freeze authority active')
  if (t.live?.is_honeypot === true) out.push('Flagged honeypot')
  return out
}

export function GuardUiTokenCard({ check, onPress }: { check: TokenCheck; onPress: () => void }) {
  const firing = Object.entries(check.signals ?? {}).filter(([, s]) => s.firing)
  const risks = liveRisks(check)
  const dd = check.drawdown_from_peak
  return (
    <Pressable accessibilityRole="button" onPress={onPress}>
      <Card className="w-full p-4">
        <Card.Body className="gap-2">
          <View className="flex-row items-center justify-between">
            <Card.Title className="text-lg font-bold">{check.symbol ?? check.mint.slice(0, 6)}</Card.Title>
            <Text className="text-base text-neutral-900 dark:text-white">{usd(check.pool?.price_usd)}</Text>
          </View>
          {check.error ? <Text className="text-sm text-neutral-500">Check unavailable: {check.error}</Text> : null}
          {typeof dd === 'number' ? (
            <Text className="text-sm text-neutral-500">{Math.round(dd * 100)}% below its peak in the last 10 days</Text>
          ) : null}
          <View className="flex-row flex-wrap gap-2">
            {firing.length === 0 && !check.error ? (
              <Chip color="success" size="sm" variant="soft">
                No measured alert firing
              </Chip>
            ) : null}
            {firing.map(([name, s]) => (
              <Chip color="danger" key={name} size="sm" variant="soft">
                {s.label ?? name}
              </Chip>
            ))}
            {risks.map((r) => (
              <Chip color="warning" key={r} size="sm" variant="soft">
                {r} (live check, not measured)
              </Chip>
            ))}
          </View>
        </Card.Body>
      </Card>
    </Pressable>
  )
}
