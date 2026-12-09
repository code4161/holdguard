# Holdguard

**Alerts for the tokens you already hold, each one shown with how often it was right.**

Holdguard is a native Android app for Seeker. It watches every SPL token in your wallet and notifies you when a
collapse alert fires. Every alert carries its measured record from Solana tokens that collapsed: how many it caught,
how early, and how often it was a false alarm. When an alert fires, one tap sells the token to SOL through Jupiter,
signed in your wallet.

Built for the Long Tail hackathon (Coingecko API x Superteam), Seeker Mobile Apps track.

**Demo video (93 seconds):** https://www.youtube.com/watch?v=7yxZLPUfH4g  
**Install:** [holdguard-seeker-arm64.apk](https://github.com/code4161/holdguard/releases/tag/v1.0.0)

<img src="docs/screenshots/01-start.png" width="200" alt="Start"> <img src="docs/screenshots/05-armed.png" width="200" alt="Alerts armed after signing"> <img src="docs/screenshots/06-sample-list.png" width="200" alt="Live sample with alerts firing"> <img src="docs/screenshots/07-alert-detail.png" width="200" alt="An alert's held-out record">

Screens from the CI emulator test, 2026-12-09.

## What the study found

The alerts are not tuned to look good. Their rules were fixed in [study/DESIGN.md](study/DESIGN.md) before any
outcome was computed, thresholds were chosen on one half of the tokens, and the other half was read once.

- Sample: 2,998 Solana pools created 30 to 44 days before the freeze, from Coingecko megafilter; 1,380 traded at least
  $20,000 in one hour. Held-out half: 697 pools, 414 of which collapsed (close at or below 20% of the running peak,
  with no recovery above 50% within 24 hours).
- **A plain price alert (down 20% within an hour) caught 32.9% of collapses**, a median 495 minutes before the
  collapse. Selling on it kept a median 3.1 times the value of selling at the collapse.
  **62% of its firings were false alarms.**
- **No other alert beat it.** "Half its 10-day peak lost" caught 36.5%, but the 95% interval on its gain over the
  plain alert (minus 0.7 to plus 8.0 points) includes zero. "Failed bounce after a 30% drop" caught 18.6% with the
  fewest false alarms on surviving tokens (0.70 per token against 1.18).

So Holdguard shows every alert with its record and says plainly which ones did not beat the plain alert. Full figures:
[study/test-result.json](study/test-result.json). One amendment was made after the first half and before the held-out
read; it is dated and explained in the design file.

## What you see

- **Guard tab.** Your wallet's tokens, each with its price, its drop from the 10-day peak, the alerts firing now, and
  live checks Coingecko reports today (mint authority still active, freeze authority, honeypot), labelled as not
  measured because they have no history.
- **Alert screen.** Each alert's state and its held-out record, the token's main pool and liquidity, and a sell button.
- **Arm alerts.** Sign once with your wallet; Android then runs the check in the background about every 15 minutes and
  sends a notification when an alert turns on. Tapping the notification opens that token's alert screen.
- **Watch mode and live sample.** Paste any wallet address, or try the live sample (tokens trending on Solana now, from
  Coingecko, plus SKR, BONK and WIF) when your test wallet holds nothing.

## How Coingecko API is used

Coingecko data is the product. The app never holds a key: it calls a small proxy ([server/proxy.py](server/proxy.py))
that holds the key and allows only three routes.

- Token info: name, symbol, GT Score, mint and freeze authority, honeypot flag, holder count and top holder share.
- Pools by token: the deepest pool, its price, liquidity and 24 hour volume.
- Pool OHLCV, 15 minute candles: the input every alert reads, with the same code the study scored
  ([study/analyse.py](study/analyse.py)).
- Trending pools on Solana: the live sample.
- The study itself: megafilter by pool age, hourly and 15 minute pool OHLCV for 1,380 pools, 4,495 calls.

Coingecko data is credited where it appears ("Powered by Coingecko API", "On-chain data provided by GeckoTerminal").
Alerts, scores and track records are Holdguard's own measurements, and the app says so.

## How Solana Mobile is used

- Scaffolded from the official template expo-kit-wallet (npx solana-mobile@latest create); native Android, Expo and
  React Native.
- Mobile Wallet Adapter: connect, Sign In With Solana to arm alerts, and sign the Jupiter sell transaction.
- Solana RPC: the wallet's SPL token accounts under both token programs, read from mainnet.
- Seeker: the connected wallet's .skr domain and the Seeker Genesis Token badge (from the template), background checks
  and notifications that only make sense on a phone in your pocket.

## Ready for the Solana dApp Store

The release APK is signed with a permanent Holdguard key (CI refuses any other signer), versioned 1.0.1 (versionCode 2),
with its own icon, store banner, listing text ([docs/dapp-store/LISTING.md](docs/dapp-store/LISTING.md)) and privacy
policy ([docs/PRIVACY.md](docs/PRIVACY.md)).

## What is new since 1 December

The first commit is the untouched template. Everything after it is new: the Guard tab, alerts and their records, the
sell flow, background checks, the proxy, the study, and the emulator test in CI.

## Run it

Install the APK from the latest release, open it, and tap Connect Wallet (any Mobile Wallet Adapter wallet, including
the test wallet from npx solana-mobile@latest device install fakewallet). With an empty wallet, use the live sample.

Build it yourself:

    cp env.example .env              # set EXPO_PUBLIC_PROXY_URL
    npm ci
    npx expo prebuild -p android
    (cd android && ./gradlew :app:assembleRelease)

Run the proxy (Python 3, standard library only):

    CG_KEY=<your Coingecko API key> PORT=8787 python3 server/proxy.py

Tests:

    python3 -m unittest server.test_proxy
    (cd study && python3 -m unittest test_analyse)

CI builds the APK on every app change and runs [e2e/connect-and-arm.yaml](e2e/connect-and-arm.yaml) and
[e2e/sample.yaml](e2e/sample.yaml) on an Android emulator with the Mobile Wallet Adapter test wallet: install,
connect, sign, armed, then live data and an alert's record.

## Reproduce the study

    CG_KEY=<key> python3 study/collect.py --days 30-44 --pages 10
    python3 study/analyse.py train
    python3 study/analyse.py test       # refuses to run twice
    python3 study/analyse.py records

Raw Coingecko responses are not redistributed; the collector rebuilds them.
