import { createMMKV } from 'react-native-mmkv'

// What survives between background runs: the armed wallet and which alerts were already announced.
const storage = createMMKV({ id: 'holdguard-guard' })

export const guardStore = {
  getArmedOwner: () => storage.getString('armedOwner') ?? null,
  setArmedOwner: (owner: string | null) => (owner ? storage.set('armedOwner', owner) : storage.remove('armedOwner')),
  getAnnounced: (): string[] => JSON.parse(storage.getString('announced') ?? '[]') as string[],
  setAnnounced: (keys: string[]) => storage.set('announced', JSON.stringify(keys)),
  getLastRun: () => storage.getNumber('lastRun') ?? null,
  setLastRun: (t: number) => storage.set('lastRun', t),
}
