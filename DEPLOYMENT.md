# HANY APPAREL — deployment and handover

Django store for onlinebrocoach.com: catalogue, cart, checkout, Fawaterk card
payments, cash on delivery, TikTok tracking, and order notification emails.

---

## 1. Before you go live

Three things must be done or the site will not work correctly in production.

### a) Replace the placeholder images

Every image in `accounts/static/images/` is a generated placeholder stamped
**REPLACE THIS FILE**. They exist so the layout renders; they must not ship.

| File | Used by |
|---|---|
| `images/testo/logo.png` | Header and footer of every page |
| `images/store/black-front.webp` / `black-back.webp` | Black tee |
| `images/store/white-front.webp` / `white-back.webp` | White tee |

Keep the same filenames and they drop straight in. Product images work best at
a 4:5 ratio (for example 1000×1250).

For products added later, the admin's image fields accept either a static path
(`images/store/name.webp`) or a full `https://` CDN URL. **Vercel's filesystem is
read-only at runtime, so file uploads cannot be stored there** — images must be
committed to the repo or hosted externally (Cloudinary, S3, Bunny).

### b) Fill in the two blanks in `test_project/credentials.py`

```python
ORDER_NOTIFICATION_EMAIL = "..."   # where order emails are sent
TIKTOK_PIXEL_ID          = "..."   # Events Manager > your pixel
TIKTOK_ACCESS_TOKEN      = "..."   # ... > Settings > Set up Events API
```

Plus the SMTP block in the same file so emails actually send. Until SMTP is
configured, notifications are written to the Vercel log instead of being sent —
nothing breaks and no order is lost, but you will not receive anything.

Gmail: `smtp.gmail.com`, port 587, TLS on, and an **app password** (Google
rejects normal account passwords).
Hostinger: `smtp.hostinger.com`, port 465, `EMAIL_USE_SSL=1`, TLS off.

### c) Set the environment variables on Vercel

Only these are required; the payment credentials are already in the code.

```
DJANGO_SECRET_KEY=<50+ random characters>
DJANGO_DEBUG=0
DJANGO_ALLOWED_HOSTS=onlinebrocoach.com,www.onlinebrocoach.com
DJANGO_CSRF_TRUSTED_ORIGINS=https://onlinebrocoach.com,https://www.onlinebrocoach.com
SITE_URL=https://onlinebrocoach.com
DATABASE_URL=<Neon pooled connection string, with ?sslmode=require>
```

Generate a secret key with:

```bash
python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
```

`SITE_URL` matters more than it looks: it builds the return URLs handed to
Fawaterk, and those cannot be relative. Get it wrong and customers are
redirected to the wrong place after paying.

---

## 2. Fawaterk setup

Credentials are hardcoded in `test_project/credentials.py` as requested.
Authentication uses the OAuth2 client-credentials grant: the app posts the
client id and secret to the token URL, caches the returned bearer token until
just before it expires, and refreshes automatically.

**Register this webhook URL** in the Fawaterk dashboard under
Integrations → Webhooks:

```
https://onlinebrocoach.com/store/payment/webhook_json/
```

The `_json` on the end is required. Fawaterk sends form-encoded data to any URL
without it. (Both formats are handled, but JSON is cleaner to debug.)

The app also passes a `webhookUrl` on each invoice it creates, which overrides
the dashboard setting for store orders. So store payments work even if the
dashboard URL is wrong — but set it anyway for the coaching payment links.

### How a card payment flows

1. Customer places the order → an invoice is created → they are redirected to
   Fawaterk. Stock is reserved at this point.
2. Fawaterk calls the webhook. The HMAC signature is verified against the Hash
   API Key before anything is trusted. The order is marked paid, the TikTok
   purchase is reported, and the notification email is sent.
3. The customer returns to the success page, which independently confirms the
   payment with Fawaterk rather than trusting the redirect.

Whichever of steps 2 and 3 lands first wins; the other becomes a no-op. A
payment that fails or is abandoned releases the reserved stock.

Every callback is logged in the admin under **Webhook events**, including ones
with bad signatures or no matching order. That is the first place to look if a
customer says they paid but the order is still pending.

> Your coaching packages use hardcoded `app.fawaterk.com/paymentRequest/...`
> links on the homepage and pricing page. Those bypass this app entirely: no
> order record, no email, no purchase event. Their webhooks will arrive here,
> find no matching order, and be logged and ignored. That is safe, just be
> aware the shop only tracks apparel orders.

---

## 3. TikTok

The pixel loads in the `<head>` of every page via
`accounts/templates/partials/tracking.html`. If `TIKTOK_PIXEL_ID` is empty the
block renders nothing at all, which keeps development traffic out of reporting.

Events: `ViewContent`, `AddToCart`, `InitiateCheckout`, `PlaceAnOrder`,
`CompletePayment`. Each is reported twice — once from the browser, once from
the server — sharing an `event_id` so TikTok merges them into one conversion.

**`CompletePayment` is TikTok's name for a purchase.** `Purchase` is Meta's
name; using it means campaign optimisation never sees your conversions.

Set `TIKTOK_TEST_EVENT_CODE` while testing so events land in the Test Events
tab, and remove it before launch.

---

## 4. Running locally

```bash
pip install -r requirements.txt
export DJANGO_DEBUG=1
python manage.py migrate
python manage.py seed_store          # sample products, optional
python manage.py createsuperuser
python manage.py runserver
```

Without `DATABASE_URL` it uses local SQLite. Without SMTP, emails print to the
console. Set `FAWATERK_LIVE=0` to point payments at staging.

Run the tests:

```bash
python manage.py test store          # 90 tests
```

---

## 5. Day-to-day admin

`/admin/`

- **Products** — price, sale price, images, visibility, ordering. Stock is per
  size under Variants; a size with 0 stock shows as sold out and cannot be
  bought.
- **Orders** — customer details, items and totals are read-only, because an
  order must always match what the customer submitted and paid. Change
  `order_status` as you fulfil, or use the bulk actions. Paid orders cannot be
  deleted; cancel them instead.
- **Webhook events** — read-only payment callback log.

---

## 5b. HanyFit Supplements (protein, creatine ...)

A fourth shop under `/supplements/`, with its own catalogue (categories,
brands, products with flavour/size variants) but the **same bag, checkout,
payments and orders** as apparel and meals. There is no login anywhere.

First time (after deploying the code):

```bash
python manage.py migrate
python manage.py seed_supplements          # the 13 categories (safe to re-run)
python manage.py seed_supplements --demo   # optional: sample products to preview
```

Then in `/admin/` > **Supplements store**:

- **Products** -- add a product, its categories and image, then add one row
  under *Variants* for each flavour/size you sell. Price and stock live on the
  variant (a 5 lb tub and a 10 lb tub cost different amounts).
- **Variants** -- a flat list sorted by lowest stock: the quickest place to
  fix counts after a delivery.
- Images are a path inside `static/` (`images/supplements/whey.webp`) or a full
  `https://` URL, exactly like apparel. The demo products use placeholder SVGs.
  Delete the `demo-*` products before you go live.
- Orders arrive in the normal **Orders** list, one line per flavour/size, and
  the owner e-mail names the flavour and size.

**Egypt and Saudi Arabia.** Delivery is 120 EGP in Egypt and 50 SAR in Saudi
Arabia (`STORE_SHIPPING_FEE_SA`). Shipping protein/creatine to Saudi Arabia
involves customs and SFDA rules; set `SUPPLEMENTS_EGYPT_ONLY=1` to limit
supplements to Egypt again (prices use the same SAR conversion as apparel).

Customers without an account can look up an order at `/supplements/track/`
with order number + phone (throttled per IP).

---

## 5c. The dashboard: running the whole business from `/dashboard/`

Log in at `/dashboard/` (the same owner account as before). The sidebar is
grouped by shop:

- **Overview**: what needs a decision today (new orders, sold-out sizes, low
  supplements), where the money came from per shop, visitors and charts.
- **Orders**: unchanged, now for apparel, supplements and meals together.
- **Apparel > Products / Categories**, **Supplements > Products / Categories /
  Brands**, **HanyFit Meals > Subscriptions / Meals / Coupons / Delivery slots /
  Closed dates / Plan prices / Reviews**.
- **Site > Media library**: every picture you uploaded.

Handy things: press **Ctrl+K** (or `/`) to jump to any page or create anything;
toggle *Visible / Featured* and edit *Order* right in the list; tick rows to
hide, show or delete many at once; the **New** button (top right) creates a
product, category, coupon or meal from anywhere.

**Apparel categories.** Create *Men* and *Women* as top-level categories, then
sub-categories such as *Leggings* or *Hoodies* by choosing a parent. Tick every
category a product belongs to. Shoppers get tabs, chips, search, size filter and
sorting on `/store/`, and each category has its own page (`/store/c/women/`)
that Google can index. A cover picture and a description make the category tile
and banner much stronger.

**Pictures.** Choose *Upload picture* on any picture field. The browser shrinks
the photo first (Vercel rejects uploads over ~4.5 MB), the server re-encodes it
as WebP (max 1600 px) and stores it in your database, and it is then served from
`/m/...` with a one-year cache header. Pasting an outside `https://` address
still works. Because pictures live in Postgres, keep an eye on database size if
you upload hundreds of large photos (each is typically 60-250 KB).

**Permissions.** Anyone with the `store.access_dashboard` permission can now
change the catalogue (not only read orders). Give it only to people you trust
with your prices and stock.

## 5d. Speed and search visibility

Changes made for speed:

- Static files now have content-hashed names and are cached for a year
  (`test_project/storage.py`). After a deploy visitors always get new CSS/JS
  and never re-download unchanged files. It tolerates missing files, so it
  cannot break `collectstatic` the way stock manifest storage can.
- The database connection is reused between requests (`DB_CONN_MAX_AGE=60`
  by default); a fresh TLS connection to Neon cost 100-300 ms per request.
  Set `DB_CONN_MAX_AGE=0` if your database refuses extra connections.
- Phones no longer download the desktop hero video.
- The dashboard overview used to run 4 queries per day plotted (360+ for the
  90-day chart); it now runs 3 in total.
- Crawlers, link previews and uploaded pictures are no longer counted as
  visits (they created a session row and a visit row each).
- The dashboard CSS/JS is a cached file instead of 14 KB of inline CSS per page.

For search engines and AI assistants (ChatGPT, Claude, Perplexity, Gemini...):

- `robots.txt` names the major search and AI crawlers and welcomes them, while
  keeping dashboard, cart, checkout and order pages private.
- `/llms.txt` is a plain-language map of your shops and live products for AI
  assistants; `/sitemap.xml` now includes apparel categories and refreshes hourly.
- Apparel and supplement pages carry FAQ content with matching `FAQPage`
  structured data, product pages carry `Product` data, and category pages are
  indexable while filtered/search pages are marked `noindex`.
- `/feeds/google-merchant.xml` is a product feed for **Google Merchant Center**
  (free product listings). Create a Merchant Center account, add this URL as a
  scheduled-fetch feed, and Google Shopping can start showing your products.
  Apparel needs a colour for full eligibility in some countries; add it to the
  product name or extend the feed if Merchant Center asks for it.

Honest note: nobody can guarantee that a search engine or an AI assistant will
mention a shop. These changes remove the technical reasons it might not, and
the rest is content and time. Submit `/sitemap.xml` in Google Search Console
and Bing Webmaster Tools, and keep product names and descriptions specific.

---

## 6. Before the first real sale

Run one live transaction end to end with a real card for a small amount:

1. Place an order, pay, confirm you land on the success page.
2. Check the order shows **Paid** in the admin.
3. Check the notification email arrived.
4. Check the webhook event is logged with `signature_valid = True`.
5. Check `CompletePayment` appears in TikTok Events Manager, counted once.

Everything in this project has been tested against the published Fawaterk and
TikTok specifications, but nothing has been run against the live services.
Step 4 in particular is worth watching: if signatures fail, the Hash API Key in
`credentials.py` does not match the one in the dashboard.

---

## 7. A note on the hardcoded credentials

`test_project/credentials.py` contains live payment secrets in plain text, at
your explicit request. Two practical consequences:

- Keep this repository **private**. The Hash API Key lets anyone forge a "paid"
  webhook and mark orders as paid without paying.
- If the repo is ever made public or handed to another developer, rotate the
  client secret and hash key in the Fawaterk dashboard.

Every value in that file already honours an environment variable of the same
name, so you can move any single secret to Vercel's environment settings later
without touching the code — the hardcoded value simply becomes the fallback.
