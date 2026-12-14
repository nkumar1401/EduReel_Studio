---
status: accepted
---

# Cloud-First Telegram Two-Pass Pipeline

To let the creator produce and publish **Reels** entirely from mobile without keeping a local PC running, **EduReel Studio** will render in the cloud, use a **Telegram Bot** as the **Mobile Bridge**, and follow a two-pass workflow (**Silent Preview** → mobile **Voiceover** → **Final Synced Reel**) for manual mobile upload.

## Considered Options

- **Local PC watcher + WhatsApp**: Rejected because the PC must stay powered on and WhatsApp Cloud API imposes a 16 MB video limit and Meta Business verification hurdles.
- **Auto-publishing via YouTube Data API**: Deferred to keep initial scope simple and avoid Google OAuth app verification while still letting the creator upload to multiple platforms from mobile.
