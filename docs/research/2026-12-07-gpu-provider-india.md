# Research — GPU provider usable from India (checkpoint C-20)

**Date:** 2026-12-07 · **Author:** CEO research sub-agent · **Status:** research only, nothing bought, no account created.
**Scope:** one T4 / L4 / A10-class GPU for a test of about **Rs 100–200**, paid with an Indian card or UPI, demo data only
(ADR-013 decision 6a, C5). Lip sync stays off any cloud until the G8 licence gate is decided (see the companion memo
`docs/research/2026-12-07-g8-licence-options.md`).

**How this was checked.** Web searches on 2026-12-07 (generic terms only, no project data). The provider pages
themselves could **not** be opened from this session (WebFetch was blocked by the session's network allowlist for
runpod.io, vast.ai, modal.com, e2enetworks.com), so every figure below is taken from the search engine's excerpt of the
cited page, accessed 2026-12-07. Treat all prices as "read in a search excerpt"; anything with no source, or where
sources disagree, is marked **UNVERIFIED**. Confirm on the live page before paying.
**Exchange rate used:** about Rs 88 per USD (**UNVERIFIED**, for rough INR only). Indian prices are shown **before 18 % GST**
unless stated.

---

## 1. Why Modal failed (from the repo)

| What | Evidence in repo |
|---|---|
| GPU calls refused without a payment method | `docs/agents/ceo/CHANGELOG.md` ("Please add a payment method to use L4/T4 GPU functions"); `docs/reports/MORNING-REPORT.md` (spike failed 2026-11-17) |
| ADR-013 left Q1/Q2 open "until P2-S runs on a workspace with an active payment method" | `docs/decisions/ADR-013-cloud-gpu-modal.md` |
| Admin parked Modal for budget; Kaggle manual trial instead | DD-53 (2026-11-22) in `docs/agents/ceo/DELEGATED-DECISIONS.md` |
| Lip sync could not go to Modal anyway (licence option (c)) | ADR-013 "Open point", ADR-012 |

For reference: Modal lists T4 at $0.000164/s (~$0.59/h) and L4 at $0.000222/s (~$0.80/h), Starter plan with $30/month
free credit — [modal.com/pricing](https://modal.com/pricing) (search excerpt, 2026-12-07). The free credit did not help
because GPU functions needed a card on file, and Modal bills in USD through a US card processor (Indian card acceptance:
**UNVERIFIED**).

## 2. Payment from India — the general rules

| Rule | Effect on us | Source (accessed 2026-12-07) |
|---|---|---|
| RBI e-mandate: recurring card charges need a registered mandate with AFA (OTP); auto-debit only up to Rs 15,000 | Foreign "auto-pay / auto-recharge" and monthly subscriptions are often declined on Indian cards. **One-time prepaid top-ups avoid this.** | [RBI notification 12341](https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12341); [Business Standard](https://www.business-standard.com/amp/article/finance/new-e-mandate-guidelines-rbi-enhances-limit-for-e-mandates-on-credit-debit-cards-to-rs-15-000-122060800417_1.html) |
| AFA (OTP / 3-D Secure) on cross-border card-not-present payments; many banks block international use by default | Enable international online use on the card first; expect some declines | [Razorpay blog](https://razorpay.com/blog/international-card-payment-failures/) |
| US processors are not told why a card was declined | Only the issuing bank can explain a decline | [RunPod FAQ: manage cards](https://docs.runpod.io/references/faq/manage-cards) |
| GST | Indian providers add 18 % GST and issue a GST invoice. Foreign providers may add GST (OIDAR) or not — **UNVERIFIED** per provider | [E2E pricing](https://www.e2enetworks.com/pricing) |
| UPI | Works only for INR-priced orders; so in practice only Indian providers (or Google Cloud after an INR prepayment) | [Paddle UPI docs](https://developer.paddle.com/concepts/payment-methods/upi) |

## 3. Providers

Legend — **Budget fit:** can a first test stay within Rs 100–200 including any minimum top-up?

### 3.1 Indian providers (INR, UPI possible)

| Provider | 1 GPU price/hour | Payment from India | Setup effort | Custom Docker | Budget fit | Sources (2026-12-07) |
|---|---|---|---|---|---|---|
| **E2E Networks** (MyAccount GPU node / TIR) | L4 **Rs 49/h** (~$0.56); T4 Rs 30–40/h (sources disagree, **UNVERIFIED**); US page L4 $0.57, T4 $0.45; A10 not listed | Prepaid INR credits (1 credit = Rs 1 + 18 % GST); Razorpay: **card, UPI, net banking, wallets**; auto-pay optional, not required | Medium: KYC with **PAN + Aadhaar (DigiLocker)**, then launch a VM with root (SSH) | Yes: it is a full VM (install Docker + NVIDIA toolkit); TIR has a private container registry | **Yes** if the minimum top-up is small (minimum **UNVERIFIED**). 2 h L4 = Rs 98 + GST ≈ Rs 116 | [e2enetworks.com/gpu-cloud](https://e2enetworks.com/gpu-cloud); [gpus/nvidia-l4](https://e2enetworks.com/gpus/nvidia-l4); [us/pricing](https://e2enetworks.com/us/pricing); [payment docs](https://docs.e2enetworks.com/docs/myaccount/billing/payment_method/); [TIR pay now](https://docs.e2enetworks.com/docs/tir/Billing_and_Usage/payNow/); [Indian signup](https://docs.e2enetworks.com/docs/myaccount/GettingStarted/Indian_customer_Signup/) |
| **JarvisLabs (India pages)** | L4 **Rs 41/h** (another page shows Rs 35.64; also $0.44/h); A5000 ~Rs 39.69/h | INR wallet recharge stated; **UPI UNVERIFIED**; GST treatment **UNVERIFIED** | Low: web console, start/pause instances, per-second or per-minute billing (pages disagree) | Custom image: third-party guide says yes — **UNVERIFIED** officially | **Likely yes** (minimum recharge **UNVERIFIED**) | [jarvislabs.ai/in](https://jarvislabs.ai/in); [in/gpu-cloud-pricing](https://jarvislabs.ai/in/gpu-cloud-pricing); [L4 blog](https://jarvislabs.ai/blog/l4-gpu-price); [third-party deploy guide](https://docs-openlaboratory-com.pages.dev/deployment/jarvislabs) |
| **Yotta Shakti Cloud** | Smallest on-demand shown is **L40S ~Rs 302/h** (third party says Rs 137/h — **UNVERIFIED**); no T4/L4 found | INR; UPI **UNVERIFIED** | Medium–high, enterprise-oriented | Serverless containers offered | **No** (one hour exceeds budget) | [shakticloud.ai/pricing](https://shakticloud.ai/pricing); [productgrowth.in](https://productgrowth.in/numbers/gpu-cloud-price-per-hour-india/) |
| **NeevCloud** | No public per-GPU INR rate found; "contact sales"; aggregator: from $1.69/GPU/h | **UNVERIFIED** | High (sales contact) | **UNVERIFIED** | **No** | [neevcloud.com/pricing.php](https://neevcloud.com/pricing.php); [Slashdot listing](https://slashdot.org/software/p/NeevCloud/) |

### 3.2 International providers (USD, card or crypto)

| Provider | 1 GPU price/hour | Payment from India | Setup effort | Custom Docker | Budget fit | Sources (2026-12-07) |
|---|---|---|---|---|---|---|
| **RunPod** | Community: L4 ~$0.44 (~Rs 39), RTX A4000 $0.17–0.25; Secure: L4 ~$0.69 | Card (Stripe) or crypto; Indian card declines reported, no reason given; minimum top-up **$10 (~Rs 880) — third-party, UNVERIFIED** | Low: pod from template, per-second billing | **Yes**, official docs | **No** if $10 minimum holds (≈ 5× budget) | [runpod.io/gpu-models/l4](https://www.runpod.io/gpu-models/l4); [gpu pricing](https://www.runpod.io/gpu-instance/pricing); [custom template docs](https://docs.runpod.io/pods/templates/create-custom-template); [billing](https://docs.runpod.io/references/billing-information); [Apatero guide](https://apatero.com/blog/getting-started-runpod-complete-beginner-guide-2025) |
| **Vast.ai** | Marketplace; consumer cards (3060/3090/A4000) often cheapest; exact T4/L4 rate **UNVERIFIED** | Card (Stripe), crypto (BitPay, Crypto.com); **minimum deposit $5 (~Rs 440)**; crypto not refundable | Low–medium; hosts vary in reliability | Yes (any Docker image) | **No** ($5 > Rs 200) | [Vast quickstart](https://docs.vast.ai/documentation/get-started/quickstart); [Vast billing](https://docs.vast.ai/documentation/reference/billing) |
| **Lambda** | A10 ~$1.29/h (stock often empty) | Card; tax added; India eligibility **UNVERIFIED** | Low | Yes (VM) | **No** | [lambda.ai/pricing](https://www.lambda.ai/pricing); [computeprices](https://computeprices.com/providers/lambda/gpus/a10) |
| **Paperspace / DigitalOcean** | A4000 $0.76/h; RTX 4000 Ada $0.76/h | Card; India specifics **UNVERIFIED** | Low | Yes | Borderline (1 h ≈ Rs 67 + tax; minimum charge **UNVERIFIED**) | [Paperspace pricing](https://docs.digitalocean.com/products/paperspace/pricing); [DO GPU Droplets](https://www.digitalocean.com/pricing/gpu-droplets) |
| **Hugging Face Spaces** | T4 small $0.40/h, T4 medium $0.60/h, L4 $0.80/h | Card (USD); Indian card issues reported in HF forum | Medium: Docker Space, billed while running | Yes (Docker Spaces) | Borderline; but a Space is a **public-facing app host**, not a queue worker | [HF Spaces GPUs](https://huggingface.co/docs/hub/main/spaces-gpus); [HF forum: payment in India](https://discuss.huggingface.co/t/payment-method-in-india/55380) |
| **Replicate** | T4 $0.000225/s ($0.81/h); L4 not found | Card (USD) | Medium: package with Cog; private deployments bill setup + idle time | Via Cog only | Borderline; idle billing risk | [replicate.com/pricing](https://replicate.com/pricing) |
| **Modal** | T4 ~$0.59/h, L4 ~$0.80/h | Card required for GPU functions (our spike failed here) | Already built (parked) | Yes | Parked (DD-53) | see §1 |
| **Google Cloud** | n/a during trial | Free trial ($300) **cannot attach GPUs or raise quota**; UPI only after an INR prepayment (typically Rs 500–1,000) on a paid account | High: billing account, GPU quota request | Yes | **No** | [GCP free trial](https://docs.cloud.google.com/free/docs/free-cloud-features); [GCP UPI](https://docs.cloud.google.com/billing/docs/resources/upi-payment-india) |
| **AWS / Azure credits** | n/a | Free tiers have no GPU instances; student/startup credits need approval and GPU quota requests — **UNVERIFIED** (not researched in depth) | High | Yes | **No** | — |

### 3.3 Free notebooks — measuring tools only, never render workers

| Service | Limits | Why not a render worker | Sources (2026-12-07) |
|---|---|---|---|
| **Kaggle** | ~30 GPU h/week (floating, shown in account settings), 12 h max session, T4 x2 or P100; may queue | Interactive notebook, no inbound network for our Redis/PostgreSQL queue, session dies after 12 h, quota per week; Kaggle terms for running services **UNVERIFIED**. Already used manually (DD-53/54). | [gpuperhour: free GPUs](https://gpuperhour.com/blog/free-cloud-gpus-and-credits); [aicreditmart guide](https://aicreditmart.com/ai-credits-providers/kaggle-free-gpu-tpu-30-hours-week-access-guide-2026/) |
| **Google Colab** | Free-tier limits **not published** and change over time; pay-as-you-go 100 compute units ≈ $10; T4 ≈ 1.19 units/h (~$0.12/h) | Same: interactive, idle timeouts, no stable endpoint, browser-tab bound. Pay-as-you-go is a cheap **manual** measuring option (~Rs 880 minimum — over budget). | [Colab FAQ](https://research.google.com/colaboratory/faq.html); [McCormick 2026](https://mccormickml.com/2024/04/23/colab-gpus-features-and-pricing/) |

## 4. Top 3 for the Rs 100–200 test

| Rank | Provider | Why | Main risk | First test cost (estimate) |
|---|---|---|---|---|
| 1 | **E2E Networks** (L4 GPU node) | INR prepaid, **UPI documented**, GST invoice, no foreign-card or e-mandate problem, full VM so the future CUDA worker image (G6) can run unchanged | KYC (PAN + Aadhaar) needed; minimum top-up and live L4 stock **UNVERIFIED** | 2 h × Rs 49 + 18 % GST ≈ **Rs 116** |
| 2 | **JarvisLabs (India)** | Cheapest L4 seen (Rs 36–41/h), INR wallet, simple console, per-second/minute billing | UPI, GST and minimum recharge **UNVERIFIED**; custom image support **UNVERIFIED** | 2 h × Rs 41 ≈ **Rs 82** (+ GST if charged) |
| 3 | **RunPod** (community L4 / A4000) | Cheapest USD option, official custom-image templates, per-second billing | $10 minimum (~Rs 880, **UNVERIFIED**) breaks the budget; Indian card declines | Rs 880 top-up, ~Rs 80 used |

## 5. Recommendation

**E2E Networks, one L4 GPU node, prepaid by UPI, for a manual 2-hour measurement with demo data only.** It is the only
option where both the payment route (UPI, INR, one-time prepaid, GST invoice) and a fitting GPU (L4, 24 GB — the ADR-013
first choice) are documented, and the cost fits about Rs 116. Before paying, the Admin should check on the live pages:
minimum credit purchase, L4 stock, and that KYC with PAN/Aadhaar is acceptable to them. Stop the node (and delete it,
since stopped nodes may still bill storage — **UNVERIFIED**) right after the test.

**Needs Admin decision (paid service, C5):** approve the spend and the account; confirm demo data only. Lip sync still
waits for the G8 licence decision. Not financial or legal advice.
