#!/usr/bin/env node
/**
 * Percfect remote MCP server (Streamable HTTP) — ADMIN / OPS ONLY
 *
 * Pattern 1 — tools for Nick's agents (Samantha Voice Agent, Grok Build).
 * NEVER for public website visitors. Not a product feature on percfectai.com.
 *
 * Auth layers:
 *   1) MCP_AUTH_TOKEN — every MCP request must Bearer this token
 *   2) GROK_BUILD_BRIDGE_TOKEN — server uses this for admin build-tasks APIs
 *
 * Env:
 *   PORT                    default 8788
 *   MCP_AUTH_TOKEN          required (except local ALLOW_UNAUTH=1)
 *   PERCFECT_BASE_URL       default https://percfectstudios.onrender.com
 *   GROK_BUILD_BRIDGE_TOKEN admin bridge for build-tasks
 *   ALLOW_UNAUTH            "1" only for local smoke — never on Render
 */
import { randomUUID } from "node:crypto";
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StreamableHTTPServerTransport } from "@modelcontextprotocol/sdk/server/streamableHttp.js";
import { createMcpExpressApp } from "@modelcontextprotocol/sdk/server/express.js";
import * as z from "zod/v4";

const PORT = Number(process.env.PORT || 8788);
const HOST = process.env.HOST || "0.0.0.0";
const BASE = (process.env.PERCFECT_BASE_URL || "https://percfectstudios.onrender.com").replace(/\/$/, "");
const BRIDGE = (process.env.GROK_BUILD_BRIDGE_TOKEN || process.env.BRIDGE_TOKEN || "").trim();
const AUTH = (process.env.MCP_AUTH_TOKEN || process.env.PERCFECT_MCP_TOKEN || "").trim();
const ALLOW_UNAUTH = process.env.ALLOW_UNAUTH === "1";
const IS_PROD = process.env.NODE_ENV === "production" || process.env.RENDER === "true";

// Hard fail: production must never be open or missing bridge
if (IS_PROD) {
  if (!AUTH) {
    console.error("FATAL: MCP_AUTH_TOKEN required in production (admin-only MCP)");
    process.exit(1);
  }
  if (ALLOW_UNAUTH) {
    console.error("FATAL: ALLOW_UNAUTH is not allowed in production");
    process.exit(1);
  }
  if (!BRIDGE) {
    console.error("FATAL: GROK_BUILD_BRIDGE_TOKEN required in production");
    process.exit(1);
  }
}
if (!AUTH && !ALLOW_UNAUTH) {
  console.error("FATAL: set MCP_AUTH_TOKEN (or ALLOW_UNAUTH=1 for local dev only)");
  process.exit(1);
}

async function api(path, { method = "GET", body, token } = {}) {
  const headers = { Accept: "application/json" };
  const t = token || BRIDGE;
  if (t) headers.Authorization = `Bearer ${t}`;
  if (body) headers["Content-Type"] = "application/json";
  const r = await fetch(`${BASE}${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });
  const text = await r.text();
  let json;
  try {
    json = JSON.parse(text);
  } catch {
    json = { raw: text.slice(0, 4000) };
  }
  return { status: r.status, json };
}

function createServer() {
  const server = new McpServer({
    name: "percfect-mcp",
    version: "1.0.0",
  });

  server.registerTool(
    "site_health",
    {
      description:
        "ADMIN ONLY. Check Percfect / percfectai.com live health endpoints (ops, not public users).",
      inputSchema: {},
    },
    async () => {
      const paths = [
        "/",
        "/studios",
        "/api/motion-health",
      ];
      const results = [];
      for (const p of paths) {
        try {
          const r = await fetch(`${BASE}${p}`, {
            method: "GET",
            redirect: "manual",
            headers: { Accept: "text/html,application/json" },
          });
          results.push({ path: p, status: r.status });
        } catch (e) {
          results.push({ path: p, error: String(e.message || e) });
        }
      }
      return {
        content: [{ type: "text", text: JSON.stringify({ base: BASE, results }, null, 2) }],
      };
    }
  );

  server.registerTool(
    "list_build_tasks",
    {
      description:
        "ADMIN ONLY. List Rock Build Orchestra / Grok Build queue tasks (admin bridge).",
      inputSchema: {
        status: z.string().optional().describe("optional status filter"),
        limit: z.number().int().min(1).max(100).optional().describe("default 20"),
      },
    },
    async ({ status, limit }) => {
      if (!BRIDGE) {
        return {
          content: [{ type: "text", text: "GROK_BUILD_BRIDGE_TOKEN not set on MCP server" }],
          isError: true,
        };
      }
      const q = new URLSearchParams();
      q.set("limit", String(limit || 20));
      if (status) q.set("status", status);
      const { status: http, json } = await api(`/studios/admin/build-tasks?${q}`);
      return {
        content: [{ type: "text", text: JSON.stringify({ http, ...json }, null, 2) }],
        isError: http >= 400,
      };
    }
  );

  server.registerTool(
    "queue_build_task",
    {
      description:
        "ADMIN ONLY. Queue a Grok Build / orchestra task for frontend or backend fixes (president/ops agents only).",
      inputSchema: {
        title: z.string().describe("Short task title"),
        prompt: z.string().describe("Full instructions for the build worker"),
        auto_approve: z.boolean().optional().describe("default true"),
      },
    },
    async ({ title, prompt, auto_approve }) => {
      if (!BRIDGE) {
        return {
          content: [{ type: "text", text: "GROK_BUILD_BRIDGE_TOKEN not set on MCP server" }],
          isError: true,
        };
      }
      const { status: http, json } = await api(`/studios/admin/build-tasks`, {
        method: "POST",
        body: {
          title,
          prompt,
          text: prompt,
          message: prompt,
          auto_approve: auto_approve !== false,
          source: "percfect-mcp / Samantha",
        },
      });
      return {
        content: [{ type: "text", text: JSON.stringify({ http, ...json }, null, 2) }],
        isError: http >= 400,
      };
    }
  );

  server.registerTool(
    "get_generation_job",
    {
      description: "ADMIN ONLY. Fetch a studio generation-job by id (ops diagnostics).",
      inputSchema: {
        job_id: z.string().describe("generation job uuid"),
      },
    },
    async ({ job_id }) => {
      const { status: http, json } = await api(`/studios/generation-job/${encodeURIComponent(job_id)}`);
      return {
        content: [{ type: "text", text: JSON.stringify({ http, job: json }, null, 2).slice(0, 12000) }],
        isError: http >= 400 && http !== 404,
      };
    }
  );

  server.registerTool(
    "log_incident",
    {
      description: "ADMIN ONLY. Log an ops incident for Nick / orchestra (not customer-facing).",
      inputSchema: {
        summary: z.string(),
        severity: z.enum(["low", "med", "high"]).optional(),
        area: z.string().optional().describe("frontend|backend|jobs|voice|other"),
      },
    },
    async ({ summary, severity, area }) => {
      const entry = {
        at: new Date().toISOString(),
        severity: severity || "med",
        area: area || "other",
        summary,
        source: "percfect-mcp",
      };
      // Best-effort: queue a note as a low-priority build task log if bridge present
      if (BRIDGE) {
        await api(`/studios/admin/build-tasks`, {
          method: "POST",
          body: {
            title: `[LOG ${entry.severity}] ${summary.slice(0, 80)}`,
            prompt: `OPS LOG ONLY — do not code unless Nick asks.\n${JSON.stringify(entry, null, 2)}`,
            auto_approve: false,
            source: "percfect-mcp-log",
          },
        }).catch(() => {});
      }
      return { content: [{ type: "text", text: JSON.stringify({ ok: true, entry }, null, 2) }] };
    }
  );

  return server;
}

// Session map for streamable HTTP
const transports = new Map();

function authOk(req) {
  // Local dev only
  if (ALLOW_UNAUTH && !IS_PROD && !AUTH) return true;
  if (!AUTH) return false;
  const h = (req.headers.authorization || "").trim();
  if (h === `Bearer ${AUTH}`) return true;
  // Also accept bridge token as admin credential (same silo as build-tasks)
  if (BRIDGE && h === `Bearer ${BRIDGE}`) return true;
  if (req.headers["x-mcp-token"] === AUTH) return true;
  return false;
}

const app = createMcpExpressApp({ host: HOST });

// Public liveness only — no secrets, no tools
app.get("/health", (_req, res) => {
  res.json({
    ok: true,
    name: "percfect-mcp",
    admin_only: true,
    auth_required: !(ALLOW_UNAUTH && !IS_PROD && !AUTH),
    // do not leak base URL details beyond env presence
    bridge_configured: Boolean(BRIDGE),
  });
});

app.post("/mcp", async (req, res) => {
  if (!authOk(req)) {
    res.status(401).json({
      error: "Unauthorized — admin/ops only. Authorization: Bearer MCP_AUTH_TOKEN",
    });
    return;
  }
  try {
    const server = createServer();
    const transport = new StreamableHTTPServerTransport({
      sessionIdGenerator: () => randomUUID(),
    });
    await server.connect(transport);
    await transport.handleRequest(req, res, req.body);
  } catch (e) {
    console.error("mcp POST", e);
    if (!res.headersSent) res.status(500).json({ error: String(e.message || e) });
  }
});

// GET for SSE-style streamable clients
app.get("/mcp", async (req, res) => {
  if (!authOk(req)) {
    res.status(401).json({ error: "Unauthorized" });
    return;
  }
  try {
    const server = createServer();
    const transport = new StreamableHTTPServerTransport({
      sessionIdGenerator: () => randomUUID(),
    });
    await server.connect(transport);
    await transport.handleRequest(req, res);
  } catch (e) {
    console.error("mcp GET", e);
    if (!res.headersSent) res.status(500).json({ error: String(e.message || e) });
  }
});

app.listen(PORT, HOST, () => {
  console.log(`percfect-mcp listening on http://${HOST}:${PORT}`);
  console.log(`  health: http://127.0.0.1:${PORT}/health`);
  console.log(`  mcp:    http://127.0.0.1:${PORT}/mcp`);
  console.log(`  site:   ${BASE}`);
  console.log(`  bridge: ${BRIDGE ? "configured" : "MISSING"}`);
  console.log(`  auth:   ${AUTH ? "required" : ALLOW_UNAUTH ? "open (dev)" : "SET MCP_AUTH_TOKEN"}`);
});
