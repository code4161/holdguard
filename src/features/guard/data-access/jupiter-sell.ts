import {
  getBase64Decoder,
  getBase64Encoder,
  getTransactionDecoder,
  getTransactionEncoder,
  type Transaction,
} from '@solana/kit'

// Jupiter Swap V2: GET /order builds the sell, the wallet signs it, POST /execute lands it.
const JUP = 'https://api.jup.ag/swap/v2'
export const SOL_MINT = 'So11111111111111111111111111111111111111112'

export interface SellOrder {
  transaction: string | null
  requestId: string
  outAmount: string
}

export async function getSellOrder(mint: string, amount: string, taker: string): Promise<SellOrder> {
  const q = new URLSearchParams({ amount, inputMint: mint, outputMint: SOL_MINT, taker })
  const res = await fetch(`${JUP}/order?${q.toString()}`)
  if (!res.ok) throw new Error(`Jupiter order answered ${res.status}`)
  const body = (await res.json()) as SellOrder
  if (!body.transaction) throw new Error('Jupiter found no route to sell this token')
  return body
}

export async function executeSell(
  order: SellOrder,
  signTransaction: (tx: Transaction) => Promise<Transaction>,
): Promise<{ signature: string; status: string }> {
  const bytes = getBase64Encoder().encode(order.transaction as string)
  const unsigned = getTransactionDecoder().decode(bytes)
  const signed = await signTransaction(unsigned)
  const signedTransaction = getBase64Decoder().decode(getTransactionEncoder().encode(signed))
  const res = await fetch(`${JUP}/execute`, {
    body: JSON.stringify({ requestId: order.requestId, signedTransaction }),
    headers: { 'content-type': 'application/json' },
    method: 'POST',
  })
  const body = (await res.json()) as { status: string; signature: string; code: number; error?: string }
  if (!res.ok || body.code !== 0) throw new Error(body.error ?? `Jupiter execute answered ${res.status}`)
  return { signature: body.signature, status: body.status }
}
