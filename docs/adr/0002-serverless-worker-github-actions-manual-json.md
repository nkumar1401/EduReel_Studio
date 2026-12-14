---
status: accepted
---

# Serverless Mobile Bridge and Manual JSON Input

**EduReel Studio** will use a **Cloudflare Worker** for 24/7 Telegram webhook handling and **GitHub Actions** for Python + FFmpeg video rendering, with **Reels** triggered by uploading manual JSON files (no cloud LLM API dependency) and **Voiceovers** collected as per-scene Telegram voice notes that automatically set each **Scene**'s duration.

## Considered Options

- **LLM-based topic-to-script in the cloud**: Rejected by creator preference in favor of manual JSON authoring (e.g., via ChatGPT or local editor) to keep full editorial control and avoid API key management.
- **Always-on Docker container (Cloud Run / Railway)**: Deferred in favor of free-tier Cloudflare Worker + GitHub Actions; the renderer remains containerized/CLI-based so migration later is straightforward.
