# B3links

**The smarter way to share.** A minimal URL shortener with a dark, responsive interface.

## Current implementation

This repository contains the original static frontend and a first functional Cloudflare Workers + D1 backend.

### Implemented in this branch
- Real short-link creation with `POST /api/links`.
- Random 8-character slugs and HTTP/HTTPS destination validation.
- Redirects from `/{slug}` to the saved destination.
- Aggregate click counter and `GET /api/links/{slug}` stats endpoint.
- Daily link-creation quota per visitor using a daily SHA-256 IP hash (raw IPs are not stored).
- QR code SVG and PNG file downloads from the browser.
- Security response headers and a health endpoint at `GET /api/health`.

### Not implemented yet
- User accounts, authenticated ownership, private links, and a personal dashboard.
- Editing/deleting links, custom domains, link expiry controls in the UI.
- Detailed analytics by country/device/referrer, campaigns, and exports.
- Automated Open Graph fetching for Link Preview.
- Payments, subscriptions, and paid-plan enforcement.

Do not market these unfinished capabilities as available. This MVP does not provide confidential or private links: anyone who knows a short slug can open it and read its aggregate click count.

## Deploy to Cloudflare

1. Create a D1 database:
   ```bash
   npx wrangler d1 create b3links-db
   ```
2. Copy the returned database ID into `wrangler.jsonc`, replacing `REPLACE_WITH_YOUR_D1_DATABASE_ID`.
3. Apply the database schema:
   ```bash
   npx wrangler d1 execute b3links-db --remote --file=./schema.sql
   ```
4. Deploy the Worker:
   ```bash
   npx wrangler deploy
   ```
5. Test the service:
   ```bash
   curl https://YOUR-WORKER-DOMAIN/api/health
   curl -X POST https://YOUR-WORKER-DOMAIN/api/links \
     -H "content-type: application/json" \
     -d '{"url":"https://example.com"}'
   ```

The Worker serves `index.html` through the Workers Assets binding. The D1 database ID must be configured before deployment. Workers Logs and Traces are enabled in the configuration. This branch has not been deployed to your Cloudflare account.

## Local development

Install Wrangler and start the local Worker:
```bash
npm install --save-dev wrangler
npx wrangler d1 create b3links-db --local
npx wrangler d1 execute b3links-db --local --file=./schema.sql
npx wrangler dev
```

## Privacy and abuse prevention

- The shortener does not fetch destination URLs server-side; it only redirects. This avoids SSRF in the shortening flow.
- The rate limiter stores a SHA-256 hash of the visitor IP combined with the UTC day, not the raw IP. This is still pseudonymous data and must be disclosed in the privacy notice.
- The daily quota is a basic abuse barrier, not a complete anti-phishing or bot-protection system.
- Add authenticated ownership, abuse reporting, moderation, and a reviewed privacy notice before a broad public launch.

## Files

- `index.html` — frontend
- `src/index.js` — Worker API and redirects
- `schema.sql` — D1 schema
- `wrangler.jsonc` — deployment configuration
- `tests/` — existing browser QA utilities
