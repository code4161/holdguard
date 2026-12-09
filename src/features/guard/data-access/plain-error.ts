import { isRateLimited } from './use-holdings'

// What a person can act on, instead of a stack trace's first line.
export function plainError(error: unknown): string {
  if (isRateLimited(error)) return "Solana's public server is busy right now. Try again in a minute."
  const text = error instanceof Error ? error.message : String(error)
  if (/cancel|declin|reject|denied/i.test(text)) return 'Cancelled in your wallet.'
  if (/network request failed|failed to fetch|timeout|timed out/i.test(text)) {
    return 'No connection. Check your internet and try again.'
  }
  if (/no wallet|wallet not found|ERROR_WALLET_NOT_FOUND/i.test(text)) return 'No Solana wallet app found on this phone.'
  return 'Something went wrong. Try again.'
}
