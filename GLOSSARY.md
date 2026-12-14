# EduReel Studio

Automated bilingual vertical-video production pipeline for educational YouTube Shorts, driven from a mobile device.

## Language

**Reel**:
A vertical 9:16 educational video project composed of ordered **Scenes** and rendered as an MP4.
_Avoid_: Short, clip, video

**Scene**:
A single timed visual segment within a **Reel**, containing bilingual headings, body text, an animated visual, optional HUD callouts, and an optional **Voiceover**.
_Avoid_: Slide, frame, card

**Voiceover**:
Creator-recorded spoken audio attached to a **Scene** or **Reel** to drive narration and final pacing.
_Avoid_: Narration, TTS, audio track

**Silent Preview**:
The first-pass rendered MP4 of a **Reel** produced without a **Voiceover** so the creator can review visuals and record timing on mobile.
_Avoid_: Draft video, Pass 1, rough cut

**Final Synced Reel**:
The second-pass rendered MP4 of a **Reel** after the creator's **Voiceover** is merged and **Scene** durations are aligned.
_Avoid_: Final cut, Pass 2, export

**Mobile Bridge**:
The **Telegram Bot** (with optional Google Drive overflow) that delivers **Silent Previews** and **Final Synced Reels** to the creator's phone and receives **Voiceovers** and topic requests.
_Avoid_: Chat app, WhatsApp bot, notification service
