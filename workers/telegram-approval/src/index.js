const json = (value, status = 200) => new Response(JSON.stringify(value), {
  status, headers: { "content-type": "application/json" }
});

function b64url(bytes) {
  let binary = "";
  for (const byte of bytes) binary += String.fromCharCode(byte);
  return btoa(binary).replace(/=/g, "").replace(/\+/g, "-").replace(/\//g, "_");
}

async function signature(secret, jobId, decision) {
  const key = await crypto.subtle.importKey(
    "raw", new TextEncoder().encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]
  );
  const mac = await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(jobId + ":" + decision));
  return b64url(new Uint8Array(mac).slice(0, 12));
}

async function telegram(env, method, payload) {
  const response = await fetch("https://api.telegram.org/bot" + env.TELEGRAM_BOT_TOKEN + "/" + method, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(payload)
  });
  if (!response.ok) throw new Error("Telegram API request failed");
  const body = await response.json();
  if (!body.ok) throw new Error("Telegram API rejected request");
  return body.result;
}

async function dispatch(env, jobId, decision, userId) {
  const response = await fetch("https://api.github.com/repos/amzy/hermes-job-hunter/actions/workflows/telegram-approval.yml/dispatches", {
    method: "POST",
    headers: {
      "Authorization": "Bearer " + env.GITHUB_DISPATCH_TOKEN,
      "Accept": "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
      "User-Agent": "hermes-job-hunter-telegram"
    },
    body: JSON.stringify({
      ref: "main",
      inputs: { job_id: jobId, decision, telegram_user_id: String(userId) }
    })
  });
  if (response.status !== 204) throw new Error("GitHub approval workflow dispatch failed");
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method === "GET" && url.pathname === "/health") return json({ ok: true });
    if (request.method !== "POST" || url.pathname !== "/telegram/webhook") return json({ error: "not found" }, 404);

    const suppliedSecret = request.headers.get("X-Telegram-Bot-Api-Secret-Token") || "";
    if (!env.TELEGRAM_WEBHOOK_SECRET || suppliedSecret !== env.TELEGRAM_WEBHOOK_SECRET) {
      return json({ error: "unauthorized" }, 401);
    }

    let update;
    try { update = await request.json(); } catch { return json({ error: "invalid json" }, 400); }

    try {
      if (update.message?.text === "/start") {
        const userId = String(update.message.from?.id || "");
        if (userId !== String(env.TELEGRAM_ALLOWED_USER_ID)) {
          await telegram(env, "sendMessage", {
            chat_id: update.message.chat.id,
            text: "This bot is private and this Telegram account is not authorized."
          });
          return json({ ok: true });
        }
        await telegram(env, "sendMessage", {
          chat_id: update.message.chat.id,
          text: "Hermes Job Hunter connected. I will send matching jobs here. Use the Approve job button to prepare an application pack; final submission always needs a second confirmation."
        });
        return json({ ok: true });
      }

      const callback = update.callback_query;
      if (!callback) return json({ ok: true });
      const userId = String(callback.from?.id || "");
      if (userId !== String(env.TELEGRAM_ALLOWED_USER_ID)) {
        await telegram(env, "answerCallbackQuery", {
          callback_query_id: callback.id,
          text: "Unauthorized Telegram account.",
          show_alert: true
        });
        return json({ ok: true });
      }

      const match = /^j:([A-Za-z0-9]{1,16}):([ar]):([A-Za-z0-9_-]{16})$/.exec(callback.data || "");
      if (!match) {
        await telegram(env, "answerCallbackQuery", {
          callback_query_id: callback.id, text: "Invalid or expired approval."
        });
        return json({ ok: true });
      }
      const [, jobId, code, provided] = match;
      const decision = code === "a" ? "approve" : "reject";
      const expected = await signature(env.TELEGRAM_CALLBACK_SECRET, jobId, decision);
      if (provided !== expected) {
        await telegram(env, "answerCallbackQuery", {
          callback_query_id: callback.id, text: "Approval signature is invalid.", show_alert: true
        });
        return json({ ok: true });
      }

      await dispatch(env, jobId, decision, userId);
      await telegram(env, "answerCallbackQuery", {
        callback_query_id: callback.id,
        text: decision === "approve" ? "Approved — preparing the application pack." : "Job rejected."
      });
      if (callback.message) {
        await telegram(env, "editMessageReplyMarkup", {
          chat_id: callback.message.chat.id,
          message_id: callback.message.message_id,
          reply_markup: { inline_keyboard: [] }
        });
      }
      return json({ ok: true });
    } catch {
      // Do not leak tokens, callback payloads, or private profile data into worker logs.
      return json({ error: "temporary processing failure" }, 500);
    }
  }
};
