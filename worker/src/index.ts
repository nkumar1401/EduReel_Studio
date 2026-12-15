export interface Env {
  STATE: KVNamespace;
  TELEGRAM_BOT_TOKEN: string;
  TELEGRAM_WEBHOOK_SECRET: string;
  GITHUB_TOKEN: string;
  GITHUB_REPO: string;
  GITHUB_WORKFLOW_FILE: string;
  GITHUB_REF: string;
  ALLOWED_CHAT_ID?: string;
}

interface ReelSession {
  jsonFileId?: string;
  jsonB64?: string;
  title: string;
  sceneCount: number;
  voiceFileIds: string[];
  brollFileIds?: string[];
}

interface TelegramUpdate {
  message?: {
    chat: { id: number };
    text?: string;
    document?: { file_id: string; file_name?: string };
    video?: { file_id: string; duration?: number };
    voice?: { file_id: string; duration?: number };
    audio?: { file_id: string; duration?: number };
  };
}

async function sendTelegramMessage(env: Env, chatId: number, text: string): Promise<void> {
  await fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendMessage`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ chat_id: chatId, text }),
  });
}

async function fetchTelegramJson(env: Env, fileId: string): Promise<{ title: string; sceneCount: number }> {
  const fileRes = await fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/getFile?file_id=${encodeURIComponent(fileId)}`);
  const fileJson = (await fileRes.json()) as { ok: boolean; result?: { file_path: string } };
  if (!fileJson.ok || !fileJson.result) {
    throw new Error("Failed to get JSON file path from Telegram");
  }
  const contentRes = await fetch(`https://api.telegram.org/file/bot${env.TELEGRAM_BOT_TOKEN}/${fileJson.result.file_path}`);
  const reel = (await contentRes.json()) as { project?: { title?: string }; scenes?: unknown[] };
  return {
    title: reel.project?.title ?? "EduReel",
    sceneCount: Array.isArray(reel.scenes) ? reel.scenes.length : 0,
  };
}

function extractJsonObject(raw: string): string | null {
  const cleaned = raw
    .replace(/^```(?:json)?\s*/i, "")
    .replace(/\s*```$/i, "")
    .trim();
  const start = cleaned.indexOf("{");
  const end = cleaned.lastIndexOf("}");
  if (start === -1 || end === -1 || end <= start) return null;
  return cleaned.slice(start, end + 1);
}

function toBase64Utf8(str: string): string {
  const bytes = new TextEncoder().encode(str);
  let bin = "";
  for (const b of bytes) bin += String.fromCharCode(b);
  return btoa(bin);
}

async function dispatchGitHubRender(
  env: Env,
  inputs: { mode: "preview" | "final"; chat_id: string; json_file_id?: string; json_b64?: string; voice_file_ids?: string; broll_file_ids?: string }
): Promise<void> {
  const url = `https://api.github.com/repos/${env.GITHUB_REPO}/actions/workflows/${env.GITHUB_WORKFLOW_FILE}/dispatches`;
  const res = await fetch(url, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${env.GITHUB_TOKEN}`,
      Accept: "application/vnd.github+json",
      "User-Agent": "EduReel-Mobile-Bridge",
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      ref: env.GITHUB_REF || "main",
      inputs: {
        mode: inputs.mode,
        chat_id: inputs.chat_id,
        json_file_id: inputs.json_file_id ?? "",
        json_b64: inputs.json_b64 ?? "",
        voice_file_ids: inputs.voice_file_ids ?? "[]",
        broll_file_ids: inputs.broll_file_ids ?? "[]",
      },
    }),
  });
  if (!res.ok) {
    const errText = await res.text();
    throw new Error(`GitHub dispatch failed (${res.status}): ${errText}`);
  }
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    if (request.method !== "POST") {
      return new Response("EduReel Mobile Bridge is running.", { status: 200 });
    }

    const secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token");
    if (env.TELEGRAM_WEBHOOK_SECRET && secret !== env.TELEGRAM_WEBHOOK_SECRET) {
      return new Response("Unauthorized", { status: 401 });
    }

    const update = (await request.json()) as TelegramUpdate;
    const msg = update.message;
    if (!msg) return new Response("OK", { status: 200 });

    const chatId = msg.chat.id;
    if (env.ALLOWED_CHAT_ID && String(chatId) !== env.ALLOWED_CHAT_ID) {
      console.log(JSON.stringify({ event: "blocked_chat", chatId }));
      return new Response("Forbidden", { status: 403 });
    }

    const stateKey = `session:${chatId}`;
    const text = (msg.text || "").trim();

    try {
      if (text === "/start" || text === "/help") {
        await sendTelegramMessage(
          env,
          chatId,
          "🎬 EduReel Studio 4K Mobile Bridge\n\n1️⃣ Paste JSON (or send a .json file) to render your 4K Silent Preview.\n2️⃣ (Optional) Send Google Flow MP4 clips, then /preview to composite them behind your HUD.\n3️⃣ Reply with one voice note per scene.\n4️⃣ Receive your 4K Final Synced Reel!\n\nCommands: /preview | /render | /reset"
        );
        return new Response("OK");
      }

      if (text === "/preview") {
        const raw = await env.STATE.get(stateKey);
        if (!raw) {
          await sendTelegramMessage(env, chatId, "⚠️ No active Reel session. Paste your JSON first!");
          return new Response("OK");
        }
        const session = JSON.parse(raw) as ReelSession;
        await dispatchGitHubRender(env, {
          mode: "preview",
          chat_id: String(chatId),
          json_file_id: session.jsonFileId,
          json_b64: session.jsonB64,
          broll_file_ids: JSON.stringify(session.brollFileIds ?? []),
        });
        await sendTelegramMessage(env, chatId, `🎬 Re-rendering 4K Preview with ${(session.brollFileIds ?? []).length} Flow B-roll clip(s)...`);
        return new Response("OK");
      }

      if (text === "/reset") {
        await env.STATE.delete(stateKey);
        await sendTelegramMessage(env, chatId, "🔄 Session cleared. Send a new .json file anytime!");
        return new Response("OK");
      }

      const extractedJson = extractJsonObject(text);
      if (extractedJson && !text.startsWith("/")) {
        let reel: { project?: { title?: string }; scenes?: unknown[] };
        try {
          reel = JSON.parse(extractedJson);
        } catch {
          await sendTelegramMessage(env, chatId, "⚠️ Invalid JSON pasted. Please check the JSON format and try again.");
          return new Response("OK");
        }
        const sceneCount = Array.isArray(reel.scenes) ? reel.scenes.length : 0;
        if (sceneCount === 0) {
          await sendTelegramMessage(env, chatId, "⚠️ That JSON has no scenes.");
          return new Response("OK");
        }
        const title = reel.project?.title ?? "EduReel";
        const jsonB64 = toBase64Utf8(extractedJson);
        const session: ReelSession = {
          jsonB64,
          title,
          sceneCount,
          voiceFileIds: [],
        };
        await env.STATE.put(stateKey, JSON.stringify(session));
        await dispatchGitHubRender(env, {
          mode: "preview",
          chat_id: String(chatId),
          json_b64: jsonB64,
        });
        await sendTelegramMessage(
          env,
          chatId,
          `🚀 Rendering Silent Preview for "${title}" (${sceneCount} scenes)... You'll receive the MP4 here in ~1-2 minutes.`
        );
        return new Response("OK");
      }

      if (msg.document) {
        if (!msg.document.file_name?.endsWith(".json")) {
          await sendTelegramMessage(env, chatId, "⚠️ Please send a .json Reel file.");
          return new Response("OK");
        }
        const meta = await fetchTelegramJson(env, msg.document.file_id);
        if (meta.sceneCount === 0) {
          await sendTelegramMessage(env, chatId, "⚠️ That JSON has no scenes.");
          return new Response("OK");
        }
        const session: ReelSession = {
          jsonFileId: msg.document.file_id,
          title: meta.title,
          sceneCount: meta.sceneCount,
          voiceFileIds: [],
        };
        await env.STATE.put(stateKey, JSON.stringify(session));
        await dispatchGitHubRender(env, {
          mode: "preview",
          chat_id: String(chatId),
          json_file_id: msg.document.file_id,
        });
        console.log(JSON.stringify({ event: "preview_dispatched", chatId, title: meta.title, scenes: meta.sceneCount }));
        await sendTelegramMessage(
          env,
          chatId,
          `🚀 Rendering Silent Preview for "${meta.title}" (${meta.sceneCount} scenes)... You'll receive the MP4 here in ~1-2 minutes.`
        );
        return new Response("OK");
      }

      if (msg.video) {
        const raw = await env.STATE.get(stateKey);
        if (!raw) {
          await sendTelegramMessage(env, chatId, "⚠️ No active Reel session. Paste your JSON first, then send Flow B-roll clips!");
          return new Response("OK");
        }
        const session = JSON.parse(raw) as ReelSession;
        session.brollFileIds = session.brollFileIds ?? [];
        session.brollFileIds.push(msg.video.file_id);
        await env.STATE.put(stateKey, JSON.stringify(session));
        const bCount = session.brollFileIds.length;
        await sendTelegramMessage(
          env,
          chatId,
          `🎞️ Saved Flow B-roll clip ${bCount}/${session.sceneCount}! Send next clip, /preview to render with Flow B-roll, or send voice notes.`
        );
        return new Response("OK");
      }

      const voice = msg.voice || msg.audio;
      if (voice) {
        const raw = await env.STATE.get(stateKey);
        if (!raw) {
          await sendTelegramMessage(env, chatId, "⚠️ No active Reel session. Send your .json file first!");
          return new Response("OK");
        }
        const session = JSON.parse(raw) as ReelSession;
        session.voiceFileIds.push(voice.file_id);
        await env.STATE.put(stateKey, JSON.stringify(session));

        const count = session.voiceFileIds.length;
        if (count >= session.sceneCount) {
          await dispatchGitHubRender(env, {
            mode: "final",
            chat_id: String(chatId),
            json_file_id: session.jsonFileId,
            json_b64: session.jsonB64,
            voice_file_ids: JSON.stringify(session.voiceFileIds),
            broll_file_ids: JSON.stringify(session.brollFileIds ?? []),
          });
          console.log(JSON.stringify({ event: "final_dispatched", chatId, title: session.title, voices: count }));
          await sendTelegramMessage(
            env,
            chatId,
            `🎉 All ${count}/${session.sceneCount} voiceovers received! Rendering your Final Synced Reel now...`
          );
        } else {
          await sendTelegramMessage(
            env,
            chatId,
            `🎙️ Saved Voiceover ${count}/${session.sceneCount}. Send Scene ${count + 1} next (or /render to build now).`
          );
        }
        return new Response("OK");
      }

      if (text === "/render") {
        const raw = await env.STATE.get(stateKey);
        if (!raw) {
          await sendTelegramMessage(env, chatId, "⚠️ No active Reel session. Send a .json file first!");
          return new Response("OK");
        }
        const session = JSON.parse(raw) as ReelSession;
        await dispatchGitHubRender(env, {
          mode: "final",
          chat_id: String(chatId),
          json_file_id: session.jsonFileId,
          json_b64: session.jsonB64,
          voice_file_ids: JSON.stringify(session.voiceFileIds),
          broll_file_ids: JSON.stringify(session.brollFileIds ?? []),
        });
        await sendTelegramMessage(env, chatId, "🚀 Rendering Final Synced Reel with your current voiceovers...");
        return new Response("OK");
      }

      await sendTelegramMessage(env, chatId, "Send a .json Reel file to start, or /help for instructions.");
      return new Response("OK");
    } catch (err) {
      console.error(JSON.stringify({ event: "worker_error", error: String(err) }));
      await sendTelegramMessage(env, chatId, `❌ Error: ${String(err)}`);
      return new Response("OK");
    }
  },
};
