// The app never holds a Coingecko key: every market read goes through the Holdguard proxy.
export const PROXY_URL = (process.env.EXPO_PUBLIC_PROXY_URL ?? '').replace(/\/$/, '')

export interface SignalRecord {
  catch_rate: number
  median_lead_min: number | null
  median_kept_x: number | null
  false_share: number
  collapsed: number
  survivors: number
  passes: boolean
}

export interface SignalState {
  firing: boolean
  label: string | null
  record: SignalRecord | null
}

export interface TokenCheck {
  mint: string
  name?: string | null
  symbol?: string | null
  error?: string
  live?: {
    gt_score: number | null
    mint_authority_active: boolean
    freeze_authority_active: boolean
    is_honeypot: boolean
    holders: number | null
    top_holders_pct: Record<string, string> | null
  }
  pool?: {
    address: string
    name: string | null
    price_usd: string | null
    reserve_usd: string | null
    volume_24h_usd: string | null
  } | null
  signals?: Record<string, SignalState>
  drawdown_from_peak?: number | null
}

export interface Attribution {
  text: string
  url: string
  onchain: string
  onchain_url: string
}

export interface CheckResponse {
  tokens: TokenCheck[]
  attribution: Attribution
  at: number
}

export async function fetchChecks(mints: string[]): Promise<CheckResponse> {
  if (!PROXY_URL) {
    throw new Error('Proxy URL is not configured')
  }
  const res = await fetch(`${PROXY_URL}/v1/check?mints=${encodeURIComponent(mints.join(','))}`)
  if (!res.ok) {
    throw new Error(`Proxy answered ${res.status}`)
  }
  return (await res.json()) as CheckResponse
}

export async function fetchSample(): Promise<{ mints: string[]; source: string }> {
  if (!PROXY_URL) {
    throw new Error('Proxy URL is not configured')
  }
  const res = await fetch(`${PROXY_URL}/v1/sample`)
  if (!res.ok) {
    throw new Error(`Proxy answered ${res.status}`)
  }
  return (await res.json()) as { mints: string[]; source: string }
}
