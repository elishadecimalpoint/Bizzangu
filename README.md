# Bizzangu

**Your business. Your way.** Bizzangu is a Kenyan digital commerce company serving international businesses. This repo holds all three of its systems:

| System | Address | What it is |
|---|---|---|
| 1. Company website | `www.yourdomain.com` | Services, pricing, portfolio, blog, enquiry form, legal pages |
| 2. Bizzangu Store | `store.yourdomain.com` | Home-organisation shop: catalogue, cart, **Paystack checkout**, order tracking, customer support |
| 3. Operations platform | `app.yourdomain.com` | Staff and client dashboard: orders, products, suppliers, sourcing, customers, support, marketplace connections, finance, users, audit log |

```
backend/    Django 5 + Django REST Framework + PostgreSQL (API, admin, background worker)
frontend/   Next.js 15 + TypeScript + Tailwind (all three systems in one app, routed by subdomain)
deploy/     Caddy config (automatic HTTPS) and backup script
docker-compose.yml   Production stack
```

## What it does

**Look and feel:** black, royal blue, blue, sky blue and white for the website and dashboard; warm brown and dark brown for the store. Includes scroll animations, a slide-out cart, pop-up notifications, loading placeholders, charts and confetti on a completed order. Animations switch off automatically for visitors who turn on "reduce motion".

**Store and payments**
- Prices are always calculated on the server; the browser can't change them.
- Customers pay on Paystack's own page, so card details never reach Bizzangu.
- An order is marked paid only after Paystack confirms the exact amount and currency, checked server to server (webhook, return page, and a re-check every 15 minutes in case a webhook was missed).
- Customers get confirmation and shipping emails, can track orders by reference and email, and can send a support request that becomes a ticket.
- **Customer accounts:** register, sign in, order history, saved address, password reset.
- **Discount codes** (percentage, fixed amount, free shipping, with minimum spend, expiry, usage limits and once per customer).
- **Shipping zones** by country, with free-shipping thresholds and delivery estimates.
- **Tax/VAT** by destination country (only add rates you're legally required to collect).
- **Stock tracking** per listing ("Only 3 left", sold out, and checkout blocked at zero).
- **Verified reviews:** only buyers can review a product, and staff approve each review before it's published.
- **Product image upload** with drag and drop.

**Operations platform**
- Clients' data is kept apart. Client users see only their own business, and staff see only the clients they're assigned to.
- Access is role-based: 9 staff roles plus client owner and client staff.
- One central product catalogue records where each product is bought (supplier offers with landed cost) and where it's sold (listings per channel).
- Orders follow enforced steps: an order can't be marked paid without a payment reference, can't be cancelled once paid (it has to be refunded), and keeps a history of every status change that can't be edited.
- Sourcing requests let you compare supplier quotations by cost per unit including shipping, then approve one.
- Support tickets support internal staff-only notes and email replies.
- Finance shows profit and loss for each currency separately, plus expenses and agency invoices (with automatic overdue marking).
- Website enquiries flow in as leads, with a hidden spam trap and rate limiting.
- **Two-factor sign-in** (authenticator app, QR setup, recovery codes), password reset by email, and password change. Two-factor can't be skipped through the Django admin.
- **Sign-in protection:** rate limits shared across all server workers, accounts paused for 15 minutes after 10 failed attempts from any address (staff and shoppers), each authenticator code usable only once, five wrong codes restarts sign-in, and staff sessions expire after 12 hours.
- **Django admin:** password-only admin sign-in is off, so staff sign in through the app with two-factor and then open `/admin`. Set `ADMIN_ALLOWED_IPS` to hide `/admin` from every other address.
- **Webhooks:** Paystack and Shopify signatures are checked, and eBay notifications are verified with eBay's public key. Unsigned notifications are stored for review but never acted on, and they're rate limited.
- **Server:** debug mode is off unless explicitly turned on. Caddy adds security headers, caps uploads at 15 MB, and serves uploaded files with a locked-down content policy. A dependency scan (`npm audit`, `pip-audit`) is clean.
- **Android:** sign-in cookies are encrypted with a key held in the Android Keystore, release builds use HTTPS only, and the payment screen loads only HTTPS pages.
- **Charts:** revenue over 7, 30 or 90 days, orders by channel, and top products.
- **CSV exports** of orders, order lines, products, customers, suppliers, expenses and invoices, protected against spreadsheet formula injection.
- **Invoice PDFs** and a secret link where clients can view an invoice and pay it by card (Paystack).
- **Website content editor:** blog articles and client testimonials, edited in the dashboard.
- **Supplier order numbers** recorded on each order line.
- Every admin action goes into an audit log that can't be changed.

**Any supplier, with or without an API**
Every paid order becomes one purchase order per supplier:
- **API suppliers** (CJdropshipping, BigBuy) are bought automatically, as described below.
- **Website suppliers** (AliExpress, Alibaba, 1688, Temu, local wholesalers — anything without a public ordering API) go to **Purchasing → Place manually**. Save the supplier's product page in the product's *Supplier product URL*. Staff then see an **Open supplier page** button, the customer's address with a copy button, and the expected cost. Press **I'm placing this now** so colleagues don't buy it twice, buy it on the supplier's site, then **I placed it myself** (supplier order number and amount paid) and **Add tracking**. The customer order moves to *supplier confirmed* and then *shipped*, and the customer is emailed the tracking.
- Supplier links and costs are only returned by the staff API. Store pages, order tracking and customer emails never include them (covered by tests).

**Automatic supplier purchasing (CJdropshipping and BigBuy)**
1. The customer pays your price; Bizzangu calculates it on the server.
2. Once payment is confirmed, Bizzangu asks the supplier for a live quote: goods plus shipping to that exact address.
3. Safety checks run first. The order goes ahead only if:
   - the profit is above `PROCUREMENT_MIN_MARGIN`;
   - today's spending limit for that supplier isn't exceeded;
   - the address is complete;
   - the currencies can be compared;
   - it's a real order, not a demo. Demo orders are never sent to a supplier.
4. Bizzangu places the order and pays it from your supplier wallet (your CJ balance or BigBuy wallet). Bizzangu's reference is sent as the supplier's order number, so a retry can never create a second order.
5. Bizzangu pulls the tracking number from the supplier, creates the shipment, marks the order shipped, emails the customer, and updates the marketplace if the order came from one.

Anything that fails a check goes to **Purchasing**, where staff can:
- see the profit, quote and full timeline;
- retry, or place the order anyway (managers only);
- record an order they placed by hand.

Failed supplier calls retry automatically after 5, 15, 60 and 180 minutes. Staff get an email alert when something needs attention.

Setting up a supplier:
1. Go to Connections → CJdropshipping (or BigBuy) → paste your API key.
2. Import products by CJ product ID or BigBuy SKU. This brings in each variant's ID and cost.
3. Place a test order with the supplier's sandbox switched on.
4. Then switch on **automatic ordering** in that supplier's settings and set a daily spending limit. It starts switched off.

> ⚠️ The CJ and BigBuy connections follow their published APIs but **have not been run against live accounts**. Lines marked `VERIFY` in `backend/apps/connect/adapters/cj.py` and `bigbuy.py` must be checked in each supplier's sandbox first. Keep enough balance in your supplier wallet, or orders will wait unpaid.

**Bizzangu Connect (marketplace integrations)**
- Each client connects their own accounts through the platform's official authorisation, so no passwords are shared. Tokens are stored encrypted.

| Platform | Status |
|---|---|
| WooCommerce | Built: key exchange, order and product import, tracking note |
| Shopify | Built: OAuth with signature checks, GraphQL order and product import, mandatory privacy webhooks |
| eBay | Built: OAuth, order and inventory import, tracking push, account-deletion handling |
| Amazon | Built: SP-API order import, shipment confirmation for orders you ship yourself |
| AliExpress / Alibaba | Placeholders: need approval on each Open Platform first |
| CJdropshipping | Built: API key connection, live quotes, automatic order and payment, tracking, product import |
| BigBuy | Built: API key connection, live quotes, automatic orders, tracking (EUR prices, so set `PROCUREMENT_FX_RATES`) |
| Demo marketplace | Test data for trying the full flow |

> ⚠️ The marketplace integrations follow each platform's published API but **have not been tested against live accounts**. Before a client connects a real account, test each one with that platform's sandbox or development store. Each adapter file starts with its setup steps.

## Deploy to a VPS (Docker)

You need an Ubuntu 22.04/24.04 server (2 GB RAM minimum, 4 GB recommended) and a domain.

**1. DNS.** Create A records pointing to the server's IP for `@`, `www`, `store` and `app`.

**2. Install Docker on the server:**
```bash
curl -fsSL https://get.docker.com | sh
```

**3. Get the code and configure:**
```bash
git clone https://github.com/elishadecimalpoint/Bizzangu.git && cd Bizzangu
cp .env.production.example .env
nano .env        # fill in every value; the comments show how to generate keys
```

**Back up `FIELD_ENCRYPTION_KEY` somewhere safe.** If you lose it, every stored marketplace connection becomes unreadable.

**4. Start everything:**
```bash
docker compose up -d --build
docker compose exec backend python manage.py createsuperuser
```
Caddy obtains HTTPS certificates automatically. Then open `https://app.yourdomain.com` and sign in.

**5. Paystack.** In the Paystack dashboard, set the webhook URL to `https://app.yourdomain.com/api/store/paystack/webhook/`. Use test keys first, place a test order, then switch to live keys.

**6. Add products.** In the dashboard, open Products → add a product → add a supplier offer (sets the cost) → add a **Bizzangu Store** listing with status *Active*. It then appears in the store.

**Updating later:**
```bash
git pull && docker compose up -d --build
```
Migrations run automatically.

**Backups:** a database dump is written daily to `./backups` and kept for 14 days. Copy that folder off the server regularly (for example with `rclone` to cloud storage). To restore:
```bash
docker compose exec -T db pg_restore -U bizzangu -d bizzangu --clean < backups/<file>.dump
```

## Run locally

```bash
# Backend
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                     # demo products and simulated checkout are on
python manage.py migrate
python manage.py setup_bizzangu
python manage.py seed_demo                               # 16 demonstration products
python manage.py createsuperuser
python manage.py runserver

# Frontend (second terminal)
cd frontend
npm install
cp .env.example .env.local
npm run dev
```
Website: http://localhost:3000 · Store: http://localhost:3000/store · Dashboard: http://localhost:3000/app · Django admin: http://localhost:8000/admin

For a ready-made demo instead of `seed_demo`, run `python manage.py seed_e2e`. It creates staff login `wesley` / `Demo-pass-2026!`, client login `maple` / `Client-pass-2026!`, discount code `WELCOME10`, shipping zones, UK VAT and a sample invoice. It works in development only.

**Android app** (`android/`)
A native Kotlin + Jetpack Compose app with two sides:
- **Shop:** browse and search products, product photos and details, cart with live server pricing (shipping, VAT, discount codes), Paystack checkout inside the app, order confirmation, order tracking, and shopper sign-in and registration.
- **Staff:** sign in with two-factor, see the dashboard, browse and update orders, and work the Purchasing queue. That includes opening the staff-only supplier link, copying the customer's address, claiming an order, recording the supplier order, and adding tracking.

Every push to `main` that changes `android/` builds the app on GitHub Actions and publishes it to the **android-latest** release (`.apk` to install on a phone, `.aab` for Google Play).
- The live addresses default to `https://store.bizzangu.com` and `https://app.bizzangu.com`. Change them in `android/app/build.gradle.kts`, or in the app under Account → Server.
- Without signing secrets, the APK is signed with a debug key. That's fine for testing. Before you publish to Google Play, create an upload key and add the repository secrets `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS` and `ANDROID_KEY_PASSWORD`. Keep the keystore safe: you need it for every future update.
- To work on it locally, open `android/` in Android Studio.

**Tests**
- Backend: `cd backend && python manage.py test apps` (88 tests, including automatic purchasing against a mocked CJ API and manual purchasing by supplier link).
- Browser: start the backend with `LOGIN_RATE=1000/minute` and `seed_e2e` loaded, then run `cd frontend && npx playwright install chromium && npm run test:e2e`. That's 13 end-to-end tests: shopping and checkout, discounts and VAT, two-factor, orders, purchasing, uploads, invoices and client isolation.
- CI runs all of these on every push, plus a PostgreSQL test run, a type check and the production build.

## Before taking real orders

1. **Legal pages:** the privacy policy and terms are templates. Have a lawyer review them for Kenya's Data Protection Act 2019 and for the UK/EU consumer rules that apply to your customers, and register with the Office of the Data Protection Commissioner if required.
2. **Paystack:** confirm your account can accept the store currency (`STORE_CURRENCY`) and international cards.
3. **Real products:** demo products are hidden from the store in production. Add real products with real supplier costs, and use only images you have the right to use.
4. **Marketplace rules:** check Amazon's and eBay's dropshipping and seller-of-record policies before listing supplier-fulfilled products there.
5. **Email:** set the SMTP settings and send yourself a test enquiry.
6. **Marketplace apps:** register each one, test it in the sandbox, then add its credentials to `.env`. The Connect page explains what each platform still needs.

## Useful commands

```bash
docker compose logs -f backend worker        # application logs
docker compose exec backend python manage.py sync_connections   # import orders now
docker compose exec backend python manage.py shell
```
