import { address, isSolanaError, SOLANA_ERROR__RPC__TRANSPORT_HTTP_ERROR, type Address } from '@solana/kit'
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

// The public RPC answers 429 when it is busy. Asking again within seconds only extends the refusal, so a 429 waits
// 30 seconds between tries and gives up after two; other failures keep the default short retries.
export function isRateLimited(error: unknown): boolean {
  return (
    isSolanaError(error, SOLANA_ERROR__RPC__TRANSPORT_HTTP_ERROR) &&
    (error.context as { statusCode?: number }).statusCode === 429
  )
}

export function useHoldings(owner: Address | null) {
  return useQuery({
    enabled: !!owner,
    queryFn: () => getHoldings(owner as Address),
    queryKey: ['holdings', owner],
    retry: (failures, error) => failures < (isRateLimited(error) ? 2 : 3),
    retryDelay: (attempt, error) => (isRateLimited(error) ? 30_000 : Math.min(1000 * 2 ** attempt, 30_000)),
    staleTime: 60 * 1000,
  })
}
