# Bizzangu Operations Platform — backend

System 3 from the Bizzangu blueprint (`app.yourdomain.com`), plus **Bizzangu Connect**,
the multi-channel integration layer. Django 5 + Django REST Framework + PostgreSQL.

Connect works for **both** Bizzangu's own stores and outside clients' stores. **Each client
authorises their own** marketplace accounts from their dashboard through the platform's own
consent screen. Bizzangu never asks for marketplace passwords.

## What's in it

| App | Covers |
|---|---|
| `accounts` | Users with role-based access: 9 staff roles from blueprint §6.5, plus `client_owner` and `client_staff`. Session login, CSRF and a login rate limit. |
| `clients` | Clients (tenants), service packages, contracts, assigned staff. Bizzangu's own retail is an internal client (`is_internal`), so Model A and Model B records stay separate. |
| `suppliers` | Supplier directory, source (Alibaba / AliExpress / direct), verification status, quality checks. |
| `products` | **One central catalogue**: `Product` → many `SupplierOffer` (where you buy it) and many `Listing` (where you sell it), each listing with its own external ID and price. |
| `orders` | Customers, orders, items, shipments. An enforced order lifecycle, a history of every status change that can't be edited, and duplicate-import prevention. |
| `connect` | Encrypted per-client connections, OAuth state, platform adapters, sync runs, integration errors, API request log, webhooks. |
| `dashboard` | Statistics calculated from real records. Demo data is left out unless you ask for it, and each currency is reported separately. |
| `core` | Tenant isolation, permissions, audit log entries that can't be changed, field encryption. |

### Data isolation rules
- Platform admins see every client.
- Other staff see the internal store plus the clients they are **assigned** to.
- Client users see only their own business. Records from other clients return 404, and writes to them return 403.

### Order lifecycle
`pending → payment_pending → paid → processing → supplier_confirmed → shipped → in_transit → delivered`
- **`paid` needs a payment reference and how it was verified** (`marketplace`, `gateway`, `manual` or `demo`). The demo option works only on demo orders.
- Once an order is paid it can't be cancelled. It has to go through `refund_pending → refunded`.
- The only way to change a status is `POST /api/orders/{id}/transition/`. Status can't be changed with PATCH.
- When syncing, the platform never moves an order backwards. If a channel reports a later status, intermediate steps are skipped and the history says so.

### Bizzangu Connect status

| Platform | Status | Auth |
|---|---|---|
| Demo marketplace | ✅ Working: test data, flagged `is_demo` | instant |
| WooCommerce | ✅ Built: orders, products, tracking note | WooCommerce `/wc-auth` key flow |
| eBay | ✅ Built: Fulfillment and Inventory APIs, tracking push, account-deletion challenge | OAuth 2.0 |
| Amazon | ✅ Built: SP-API Orders, MFN shipment confirmation | LWA OAuth |
| Shopify | ⏳ Placeholder: must use the GraphQL Admin API | — |
| AliExpress | ⏳ Placeholder: needs Open Platform and dropshipping approval | — |
| Alibaba.com | ⏳ Placeholder: needs Open Platform approval | — |

> **Important:** the eBay, Amazon and WooCommerce adapters follow the published APIs but
> **have not been run against live or sandbox accounts yet**. Test each one in its sandbox
> before any client connects a real account.

Platforms are added as adapters in `apps/connect/adapters/`. Each adapter converts its API's
data into `NormalizedOrder` and `NormalizedListing`, so marketplace-specific code never leaks
into the rest of the system.

## Run it locally

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                   # then edit
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"  # → FIELD_ENCRYPTION_KEY
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_demo           # 16 home-organisation demo products (figures illustrative)
python manage.py runserver
python manage.py test apps           # 22 tests
```

Without the `POSTGRES_*` variables it uses SQLite. Use PostgreSQL for anything beyond local testing.

Admin: `http://localhost:8000/admin/` · API root: `http://localhost:8000/api/`

## Key API endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/auth/csrf/` | Set the CSRF cookie (call first from Next.js) |
| POST | `/api/auth/login/` · `/logout/` · GET `/me/` | Session auth |
| GET | `/api/dashboard/?include_demo=1&client=ID` | Statistics |
| CRUD | `/api/clients/ suppliers/ categories/ products/ supplier-offers/ listings/ customers/ orders/ shipments/ users/` | Modules |
| POST | `/api/orders/{id}/transition/` | `{status, note, payment_reference, payment_source}` |
| POST | `/api/shipments/{id}/push-tracking/` | Send tracking to the source channel |
| GET | `/api/connect/platforms/` | What can be connected, and why not |
| POST | `/api/connect/start/` | `{platform, client?, store_url?}` → `authorization_url` |
| GET | `/api/connect/callback/<platform>/` | OAuth return; redirects to `FRONTEND_BASE_URL/connect` |
| POST | `/api/connect/connections/{id}/sync/` | `{kind: "orders" \| "listings"}` |
| POST | `/api/connect/connections/{id}/disconnect/` | Wipes stored credentials |
| GET | `/api/connect/errors/` | Integration errors (unmatched SKUs, failed pushes) |
| GET | `/api/audit-logs/` | Admin only |

Scheduled import: `python manage.py sync_connections` (run every 15 minutes with cron or a systemd timer).

## Before going live
1. Set `DJANGO_DEBUG=false`, a real `DJANGO_SECRET_KEY` and `FIELD_ENCRYPTION_KEY`, and serve over HTTPS. Settings won't start without these keys. Back up the encryption key: if it's lost, every stored token is lost too.
2. Register each marketplace app (see the docstring at the top of each adapter) and test it in the sandbox.
3. eBay production keysets: build the personal-data deletion handler for account-deletion notices (marked TODO in `connect/views.py`).
4. Move sync work to a task queue (Celery or RQ) once there are many clients. Today it runs inside the request.
5. Check each marketplace's dropshipping and seller-of-record rules before listing supplier-fulfilled products on Amazon or eBay.
6. Amazon buyer names and addresses are restricted data and need extra approval. The adapter doesn't request them.

## Next steps (not built yet)
- Next.js + TypeScript + Tailwind frontend for staff and clients
- Shopify adapter (GraphQL), then AliExpress and Alibaba once approved
- Supplier sourcing requests and quotations (the Alibaba workflow), support tickets, finance module
- Systems 1 and 2 (WordPress corporate site, WooCommerce store), which connect through the WooCommerce adapter
