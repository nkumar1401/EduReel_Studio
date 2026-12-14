# Mobile Cloud Automation Setup (Telegram + Cloudflare Worker + GitHub Actions)

Follow these 4 steps once to run **EduReel Studio** 100% in the cloud ($0/month free tier) and receive/record everything on your phone.

---

## 1. Create Your Telegram Bot
1. Open Telegram and message `@BotFather` → `/newbot`.
2. Copy your **Bot Token** (`TELEGRAM_BOT_TOKEN`).
3. Message `@userinfobot` to get your numeric **Chat ID** (`ALLOWED_CHAT_ID`).

---

## 2. Push Repo to GitHub & Add Secret
1. Push this `EduReel_Studio` folder to a GitHub repository (e.g. `yourname/EduReel_Studio`).
2. In your GitHub repo, go to **Settings → Secrets and variables → Actions → New repository secret**:
   - Name: `TELEGRAM_BOT_TOKEN`
   - Value: your Telegram bot token
3. Create a GitHub Personal Access Token (fine-grained, with **Actions: Read and write** permission for this repo) to use as `GITHUB_TOKEN`.

---

## 3. Deploy the Cloudflare Worker (`worker/`)
```bash
cd worker
npm install
npx wrangler kv namespace create STATE
```
1. Copy the KV `id` printed by Wrangler into `worker/wrangler.jsonc` (replacing `REPLACE_WITH_YOUR_KV_NAMESPACE_ID`).
2. Set the Worker secrets:
```bash
npx wrangler secret put TELEGRAM_BOT_TOKEN
npx wrangler secret put TELEGRAM_WEBHOOK_SECRET   # any random secret string
npx wrangler secret put GITHUB_TOKEN
npx wrangler secret put GITHUB_REPO             # e.g. yourname/EduReel_Studio
npx wrangler secret put ALLOWED_CHAT_ID         # your Telegram numeric chat ID
```
3. Deploy:
```bash
npx wrangler deploy
```

---

## 4. Connect Telegram Webhook
Run once in your browser or terminal (replacing `<BOT_TOKEN>`, `<WORKER_URL>`, and `<WEBHOOK_SECRET>`):
```text
https://api.telegram.org/bot<BOT_TOKEN>/setWebhook?url=<WORKER_URL>&secret_token=<WEBHOOK_SECRET>
```

---

## Daily Mobile Workflow
1. Send any Reel `.json` file (like `content/earth_rotation.json`) to your Telegram Bot.
2. Receive the **Silent Preview** MP4 + per-scene script prompts in ~1–2 minutes.
3. Reply with **one voice note per scene** from your phone.
4. Receive the **Final Synced Reel** MP4 directly in Telegram—download and upload anywhere from mobile!
