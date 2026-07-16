#!/usr/bin/env node
/**
 * Samantha — connect to xAI Voice Agent by agent_id
 *
 *   cd voice_agents/samantha && npm install && node connect.mjs "Your message"
 *
 * Env: XAI_API_KEY, XAI_VOICE_AGENT_ID (in .env)
 */
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";
import WebSocket from "ws";

const __dirname = path.dirname(fileURLToPath(import.meta.url));

function loadEnv() {
  const envPath = path.join(__dirname, ".env");
  if (!fs.existsSync(envPath)) return;
  for (const line of fs.readFileSync(envPath, "utf8").split("\n")) {
    const t = line.trim();
    if (!t || t.startsWith("#") || !t.includes("=")) continue;
    const i = t.indexOf("=");
    const k = t.slice(0, i).trim();
    const v = t.slice(i + 1).trim().replace(/^["']|["']$/g, "");
    if (!process.env[k]) process.env[k] = v;
  }
}

loadEnv();

const API_KEY = process.env.XAI_API_KEY;
const AGENT_ID = process.env.XAI_VOICE_AGENT_ID || "agent_YgbN2bA3cLmbqmsA";
const userText =
  process.argv.slice(2).join(" ") ||
  "Hello. Who are you? One short sentence.";

// Optional: override agent instructions for this session only
const OVERRIDE = process.env.SAMANTHA_OVERRIDE_INSTRUCTIONS === "1";
const SYSTEM_PATH = path.join(__dirname, "SYSTEM_PROMPT.md");

if (!API_KEY) {
  console.error("Missing XAI_API_KEY");
  process.exit(1);
}

const url = `wss://api.x.ai/v1/realtime?agent_id=${encodeURIComponent(AGENT_ID)}`;
console.error(`Connecting agent=${AGENT_ID}`);

const ws = new WebSocket(url, {
  headers: { Authorization: `Bearer ${API_KEY}` },
});

let transcript = "";
let hydrated = false;
let sentUser = false;

function sendUserTurn() {
  if (sentUser) return;
  sentUser = true;
  if (OVERRIDE && fs.existsSync(SYSTEM_PATH)) {
    const instructions = fs.readFileSync(SYSTEM_PATH, "utf8");
    ws.send(
      JSON.stringify({
        type: "session.update",
        session: { instructions },
      })
    );
  }
  ws.send(
    JSON.stringify({
      type: "conversation.item.create",
      item: {
        type: "message",
        role: "user",
        content: [{ type: "input_text", text: userText }],
      },
    })
  );
  // brief gap so the item is registered before response.create
  setTimeout(() => {
    ws.send(JSON.stringify({ type: "response.create" }));
    console.error("sent user turn");
  }, 200);
}

ws.on("open", () => console.error("ws open — waiting for agent session…"));

ws.on("message", (raw) => {
  let event;
  try {
    event = JSON.parse(raw.toString());
  } catch {
    return;
  }
  const t = event.type || "";

  if (t === "session.updated" && !hydrated) {
    hydrated = true;
    const instr = (event.session && event.session.instructions) || "";
    console.error("agent hydrated, instructions:", (instr.slice(0, 80) || "(empty)").replace(/\n/g, " "));
    // small delay so agent config settles
    setTimeout(sendUserTurn, 300);
  }

  // Some agent sessions only emit session.created; fall back after timeout
  if (t === "session.created" && !hydrated) {
    setTimeout(() => {
      if (!sentUser) {
        console.error("no session.updated yet — sending turn anyway");
        hydrated = true;
        sendUserTurn();
      }
    }, 2500);
  }

  if (
    t === "response.output_audio_transcript.delta" ||
    t === "response.output_text.delta"
  ) {
    const d = event.delta || "";
    if (d) {
      process.stdout.write(d);
      transcript += d;
    }
  }

  if (t === "response.done" || t === "response.completed") {
    const status = event.response?.status || "";
    process.stdout.write("\n");
    console.error(`[done] status=${status} chars=${transcript.length}`);
    // cancelled still often has audio transcript — treat as success if we got text
    ws.close();
    if (!transcript) process.exitCode = 1;
  }

  if (t === "error") {
    console.error("error", JSON.stringify(event).slice(0, 400));
    ws.close();
    process.exitCode = 1;
  }
});

ws.on("error", (err) => {
  console.error("ws error", err.message);
  process.exit(1);
});
