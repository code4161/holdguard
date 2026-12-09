# Demo video narration

Read by the macOS Aman (English, India) voice over a screen recording of the CI emulator run, with the narration
burned in as captions. Each line plays over the part of the recording named before it.

**Start screen.** Holdguard watches the tokens you already hold on Solana and warns you when one starts to collapse.
Every alert comes with its own track record, so you know how far to trust it.

**Connect and authorize.** It is a native Android app for Seeker. You connect any Mobile Wallet Adapter wallet. Here it
is the Solana Mobile test wallet.

**Sign and arm.** You sign once to arm alerts for this wallet. From then on Android runs the check in the background
about every fifteen minutes, and a notification opens the token's alert screen.

**Live sample.** This test wallet holds nothing, so here is the live sample: the tokens trending on Solana right now,
from Coingecko, plus SKR, BONK and WIF. The list opens with how many have an alert firing, those first. Each card shows the drop from the ten day peak and the alerts firing now. Mint and
freeze authority are live checks, labelled as not measured, because there is no history to test them on.

**Alert screen.** Every alert shows how it did on Solana tokens that really collapsed. We collected 2,998 pools from
Coingecko, kept the 1,380 that traded, fixed the rules before looking, and read the held-out half once. The plain price
alert, down twenty percent within an hour, caught a third of the collapses, a median eight hours early, and selling on it
kept three times the value of selling at the bottom. But six in ten of its alerts were false.

**Records and credit.** No smarter alert beat it, and the app says so instead of hiding it. When you hold the token, one
tap sells it to SOL through Jupiter, signed in your wallet. The Coingecko key never ships in the app: a small proxy holds
it and serves token info, pools, fifteen minute candles and trending pools. The study, the proxy and an emulator test of
this exact flow are all in the repository.
