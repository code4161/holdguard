import { address } from '@solana/kit'
import * as BackgroundTask from 'expo-background-task'
import * as Notifications from 'expo-notifications'
import { AndroidImportance } from 'expo-notifications'
import * as TaskManager from 'expo-task-manager'
import { Platform } from 'react-native'

import { fetchChecks } from './guard-proxy'
import { guardStore } from './guard-store'
import { getHoldings } from './use-holdings'

export const GUARD_TASK = 'holdguard-check'
const CHANNEL = 'holdguard-alerts'

// One check of the armed wallet: announce each alert the first time it fires, and forget it once it stops.
export async function runGuardCheck(): Promise<number> {
  const owner = guardStore.getArmedOwner()
  if (!owner) return 0
  const holdings = await getHoldings(address(owner))
  if (holdings.length === 0) return 0
  const res = await fetchChecks(holdings.map((h) => h.mint).slice(0, 20))
  const before = new Set(guardStore.getAnnounced())
  const now: string[] = []
  let sent = 0
  for (const t of res.tokens) {
    for (const [name, s] of Object.entries(t.signals ?? {})) {
      if (!s.firing) continue
      const key = `${t.mint}:${name}`
      now.push(key)
      if (before.has(key)) continue
      const r = s.record
      const record = r
        ? ` Measured: fired in time on ${Math.round(r.catch_rate * 100)}% of ${r.collapsed} collapses, ${Math.round(r.false_share * 100)}% false alarms.`
        : ''
      await Notifications.scheduleNotificationAsync({
        content: {
          body: `${s.label ?? name}.${record} Tap to review or sell.`,
          data: { url: `/guard/${t.mint}` },
          title: `${t.symbol ?? 'Token'}: alert`,
        },
        trigger: null,
      })
      sent += 1
    }
  }
  guardStore.setAnnounced(now)
  guardStore.setLastRun(Date.now())
  return sent
}

TaskManager.defineTask(GUARD_TASK, async () => {
  try {
    await runGuardCheck()
    return BackgroundTask.BackgroundTaskResult.Success
  } catch {
    return BackgroundTask.BackgroundTaskResult.Failed
  }
})

export async function armGuard(owner: string): Promise<boolean> {
  if (Platform.OS === 'android') {
    await Notifications.setNotificationChannelAsync(CHANNEL, {
      importance: AndroidImportance.HIGH,
      name: 'Holdguard alerts',
    })
  }
  const perm = await Notifications.requestPermissionsAsync()
  guardStore.setArmedOwner(owner)
  // Android runs it at most every 15 minutes, and only when the system allows.
  await BackgroundTask.registerTaskAsync(GUARD_TASK, { minimumInterval: 15 })
  return perm.granted
}

export async function disarmGuard() {
  guardStore.setArmedOwner(null)
  guardStore.setAnnounced([])
  if (await TaskManager.isTaskRegisteredAsync(GUARD_TASK)) {
    await BackgroundTask.unregisterTaskAsync(GUARD_TASK)
  }
}

Notifications.setNotificationHandler({
  handleNotification: async () => ({
    shouldPlaySound: true,
    shouldSetBadge: false,
    shouldShowBanner: true,
    shouldShowList: true,
  }),
})
