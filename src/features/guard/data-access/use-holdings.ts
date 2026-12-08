import { address, type Address } from '@solana/kit'
import { useQuery } from '@tanstack/react-query'

import { mainnetRpc } from '@/features/wallet/data-access/mainnet-rpc'

const TOKEN_PROGRAMS = [
  address('TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA'),
  address('TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb'),
]

export interface Holding {
  mint: string
  amount: string
  decimals: number
  uiAmount: number
}

// Holdings are read from mainnet whatever cluster the app targets: that is where the tokens worth guarding live.
export async function getHoldings(owner: Address): Promise<Holding[]> {
  const out: Holding[] = []
  for (const programId of TOKEN_PROGRAMS) {
    const res = await mainnetRpc.getTokenAccountsByOwner(owner, { programId }, { encoding: 'jsonParsed' }).send()
    for (const acc of res.value) {
      const info = (acc.account.data as { parsed: { info: { mint: string; tokenAmount: Record<string, unknown> } } })
        .parsed.info
      const amt = info.tokenAmount as { amount: string; decimals: number; uiAmount: number | null }
      if (amt.amount !== '0') {
        out.push({ mint: info.mint, amount: amt.amount, decimals: amt.decimals, uiAmount: amt.uiAmount ?? 0 })
      }
    }
  }
  return out
}

export function useHoldings(owner: Address | null) {
  return useQuery({
    enabled: !!owner,
    queryFn: () => getHoldings(owner as Address),
    queryKey: ['holdings', owner],
    staleTime: 60 * 1000,
  })
}
