/**
 * Async studio jobs — instant ack, background render, poll for result.
 * Browser UI uses SESSION cookies only — never X-API-Key.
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

    // WEBSITE ONLY — session login routes. Do NOT use /api/generation-job here:
    // that path is for Kodi/API keys and used to show "API key required" in the browser.
    const pollUrls = [
      '/percfectstudios/generation-job/' + encodeURIComponent(jobId),
      '/studios/generation-job/' + encodeURIComponent(jobId),
    ];
    let urlIdx = 0;
    let hardFailStreak = 0;

    while (Date.now() < deadline) {
      let res;
      let data = {};
      try {
        res = await fetch(pollUrls[urlIdx], {
          credentials: 'same-origin',
          headers: { Accept: 'application/json' },
        });
        try { data = await res.json(); } catch (_e) { data = {}; }
      } catch (_net) {
        await new Promise((r) => setTimeout(r, interval));
        continue;
      }

      // Job not in store yet — normal race, keep waiting on same URL
      if (res.status === 404) {
        hardFailStreak = 0;
        if (onProgress) onProgress({ status: 'queued' }, 'Starting…');
        await new Promise((r) => setTimeout(r, interval));
        continue;
      }

      // Auth / session
      if (res.status === 401 || res.status === 403) {
        const msg = String((data && data.error) || '');
        if (/api key/i.test(msg)) {
          // Wrong endpoint flavor — try next session path, never surface API key to UI
          if (urlIdx < pollUrls.length - 1) {
            urlIdx += 1;
            continue;
          }
          throw new Error('Session expired — refresh and log in, then try again.');
        }
        throw new Error(msg || 'Log in to continue.');
      }

      if (res.status >= 500 || res.status === 502 || res.status === 503) {
        hardFailStreak += 1;
        if (hardFailStreak > 2 && urlIdx < pollUrls.length - 1) {
          urlIdx += 1;
          hardFailStreak = 0;
        }
        await new Promise((r) => setTimeout(r, interval));
        continue;
      }

      if (!res.ok) {
        throw new Error((data && data.error) || ('Job poll failed (' + res.status + ').'));
      }

      hardFailStreak = 0;
      if (!deadlineSet && data.kind) {
        deadline = Date.now() + deadlineForKind(data.kind);
        deadlineSet = true;
      }
      if (onProgress) onProgress(data, queueLabel(data));
      if (data.status === 'done') {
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
