/**
 * Async studio jobs — instant ack, background render, poll for result.
 * Up to 15 parallel task operators (one xAI key each); extras queue fairly.
 */
(function (global) {
  const POLL_MS = 1000;
  const DEADLINE_IMAGE_MS = 90000;
  const DEADLINE_VIDEO_MS = 600000;

  function deadlineForKind(kind) {
    if (kind === 'image') return DEADLINE_IMAGE_MS;
    return DEADLINE_VIDEO_MS;
  }

  function queueLabel(data) {
    if (data.status === 'queued' && data.queue_ahead > 0) {
      return `In queue — ${data.queue_ahead} ahead of you…`;
    }
    if (data.status === 'queued' || data.status === 'pending') {
      return 'Starting…';
    }
    if (data.status === 'processing') {
      return 'Rendering…';
    }
    return 'Working…';
  }

  async function pollStudioJob(jobId, opts) {
    const interval = (opts && opts.intervalMs) || POLL_MS;
    const onProgress = opts && opts.onProgress;
    let deadline = Date.now() + ((opts && opts.deadlineMs) || DEADLINE_VIDEO_MS);
    let deadlineSet = !!(opts && opts.deadlineMs);
    // Session-auth poll paths only (never require X-API-Key for the website UI).
    // /api/generation-job also accepts login cookies now; keep it as last fallback.
    const pollUrls = [
      '/percfectstudios/generation-job/' + encodeURIComponent(jobId),
      '/studios/generation-job/' + encodeURIComponent(jobId),
      '/api/generation-job/' + encodeURIComponent(jobId),
    ];
    let urlIdx = 0;

    while (Date.now() < deadline) {
      const res = await fetch(pollUrls[urlIdx], {
        credentials: 'same-origin',
        headers: { Accept: 'application/json' },
      });
      let data;
      try { data = await res.json(); } catch (_e) { data = {}; }

      // Soft 404 = job not written yet — keep polling same path (do NOT jump to API-key route)
      if (res.status === 404) {
        if (onProgress) onProgress({ status: 'queued' }, 'Starting…');
        await new Promise((r) => setTimeout(r, interval));
        continue;
      }

      // Wrong host path (hard 404 HTML) or route missing — try next URL once
      if (res.status === 405 || res.status === 502 || res.status === 503) {
        if (urlIdx < pollUrls.length - 1) {
          urlIdx += 1;
          continue;
        }
      }

      // Legacy: if a path still demands API key, skip it (browser has cookies, not X-API-Key)
      if (res.status === 401 && data && /api key/i.test(String(data.error || ''))) {
        if (urlIdx < pollUrls.length - 1) {
          urlIdx += 1;
          continue;
        }
        throw new Error('Session expired — log in again and retry.');
      }

      if (!res.ok) throw new Error(data.error || ('Job poll failed (' + res.status + ').'));
      if (!deadlineSet && data.kind) {
        deadline = Date.now() + deadlineForKind(data.kind);
        deadlineSet = true;
      }
      if (onProgress) onProgress(data, queueLabel(data));
      if (data.status === 'done') {
        // Unwrap nested result if present
        if (data.result && typeof data.result === 'object' && data.result.url && !data.url) {
          return Object.assign({}, data, data.result);
        }
        return data;
      }
      if (data.status === 'failed') {
        throw new Error(data.error || (data.result && data.result.error) || 'Generation failed.');
      }
      await new Promise((r) => setTimeout(r, interval));
    }
    throw new Error('Still rendering — check your gallery in a minute.');
  }

  async function resolveGenerationResponse(res, opts) {
    let data;
    try { data = await res.json(); } catch (_e) { data = {}; }
    if (!res.ok) {
      const err = new Error(data.error || 'Generation failed.');
      err.data = data;
      throw err;
    }
    if (data.job_id && data.async) {
      return pollStudioJob(data.job_id, opts);
    }
    return data;
  }

  async function postQueued(url, body, opts) {
    const res = await fetch(url, {
      method: 'POST',
      body,
      credentials: 'same-origin',
      headers: body instanceof FormData ? undefined : { 'Content-Type': 'application/json', Accept: 'application/json' },
    });
    return resolveGenerationResponse(res, opts);
  }

  global.PercfectStudioJobs = { pollStudioJob, resolveGenerationResponse, queueLabel, postQueued };
})(window);