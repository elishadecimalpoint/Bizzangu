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

**Store and payments**
- Prices are always calculated on the server; the browser can't change them.
- Customers pay on Paystack's own page, so card details never reach Bizzangu.
- An order is marked paid only after Paystack confirms the exact amount and currency, checked server to server (webhook, return page, and a re-check every 15 minutes in case a webhook was missed).
- Customers get confirmation and shipping emails, can track orders by reference and email, and can send a support request that becomes a ticket.

**Operations platform**
- Clients' data is kept apart. Client users see only their own business, and staff see only the clients they're assigned to.
- Access is role-based: 9 staff roles plus client owner and client staff.
- One central product catalogue records where each product is bought (supplier offers with landed cost) and where it's sold (listings per channel).
- Orders follow enforced steps: an order can't be marked paid without a payment reference, can't be cancelled once paid (it has to be refunded), and keeps a history of every status change that can't be edited.
- Sourcing requests let you compare supplier quotations by cost per unit including shipping, then approve one.
- Support tickets support internal staff-only notes and email replies.
- Finance shows profit and loss for each currency separately, plus expenses and agency invoices (with automatic overdue marking).
- Website enquiries flow in as leads, with a hidden spam trap and rate limiting.
- Every admin action goes into an audit log that can't be changed.

**Bizzangu Connect (marketplace integrations)**
- Each client connects their own accounts through the platform's official authorisation, so no passwords are shared. Tokens are stored encrypted.

| Platform | Status |
|---|---|
| WooCommerce | Built: key exchange, order and product import, tracking note |
| Shopify | Built: OAuth with signature checks, GraphQL order and product import, mandatory privacy webhooks |
| eBay | Built: OAuth, order and inventory import, tracking push, account-deletion handling |
| Amazon | Built: SP-API order import, shipment confirmation for orders you ship yourself |
| AliExpress / Alibaba | Placeholders: need approval on each Open Platform first |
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

Tests: `cd backend && python manage.py test apps` (37 tests). CI runs them on PostgreSQL, along with a frontend type check and build, on every push.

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
