# Holdguard privacy policy

Effective 9 December 2026.

Holdguard has no accounts, no analytics and no advertising. It never sees your private keys: every signature happens
in your wallet app through Mobile Wallet Adapter.

## What leaves your phone

- **Your wallet address, to Solana.** To list your tokens, the app asks a public Solana RPC endpoint
  (api.mainnet-beta.solana.com) for the token accounts of the address you connect or paste.
- **Token addresses, to the Holdguard server.** To check your tokens, the app sends their mint addresses (never your
  wallet address) to the Holdguard server, which asks Coingecko for prices, pools and candles. The server's log keeps
  the time and the requested path, which includes those mint addresses. It does not log your IP address.
- **Sell requests, to Jupiter.** Only when you tap Sell, the app asks Jupiter (api.jup.ag) for a quote and a
  transaction, which includes your wallet address and the amount, and sends the signed transaction to Jupiter to land.

Solana, Coingecko and Jupiter handle what they receive under their own policies.

## What stays on your phone

The wallet you armed, which alerts were already announced, and the time of the last background check. Disarming or
uninstalling the app removes them.

## Notifications

Holdguard asks permission to show notifications and uses it only for alerts on your tokens.

## Contact

Open an issue at https://github.com/code4161/holdguard/issues.
