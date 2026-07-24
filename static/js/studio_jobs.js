/**
 * Async studio jobs — instant ack, background render, poll for result.
 * Website uses SESSION cookies only (never X-API-Key / "API key required").
 */
(function (global) {
  // Generation optimization: snappier browser poll so UI notices "done" ASAP
  const POLL_MS_IMAGE = 400;
  const POLL_MS_VIDEO = 800;
  const POLL_MS = POLL_MS_IMAGE;
  // 3 min allows ref rehost + edit path under load after batch runs
  const DEADLINE_IMAGE_MS = 180000;
  const DEADLINE_VIDEO_MS = 600000;

  function deadlineForKind(kind) {
    // Character restyle rebuilds 4 angles — needs video-length budget
    if (
      kind === 'image' ||
      kind === 'batch' ||
      kind === 'character_one' ||
      kind === 'character_finalize' ||
      kind === 'character_refine' ||
      kind === 'api_image' ||
      kind === 'picture_logo' ||
      kind === 'trading_card' ||
      kind === 'princess_image' ||
      kind === 'motion_save_background'
    ) {
      // batch / multi-angle builds can take longer than a single image
      if (kind === 'batch' || kind === 'character_finalize' || kind === 'character_restyle') {
        return Math.max(DEADLINE_IMAGE_MS, 240000);
      }
      return DEADLINE_IMAGE_MS;
    }
    // Motion extract / retarget can be long (local MediaPipe + optional gen)
    if (
      kind === 'motion_retarget' ||
      kind === 'motion_build_character' ||
      kind === 'motion_build_character_preview'
    ) {
      return DEADLINE_VIDEO_MS;
    }
    return DEADLINE_VIDEO_MS;
  }

  function pollIntervalForKind(kind) {
    if (
      kind === 'video' ||
      kind === 'extend' ||
      kind === 'spin' ||
      kind === 'arena' ||
      kind === 'fight' ||
      kind === 'api_video' ||
      kind === 'character_restyle' ||
      kind === 'character_split_version' ||
      kind === 'character_finalize' ||
      kind === 'motion_retarget' ||
      kind === 'motion_build_character' ||
      kind === 'motion_build_character_preview' ||
      kind === 'motion_save_background'
    ) {
      return POLL_MS_VIDEO;
    }
    return POLL_MS_IMAGE;
  }

  /** Flatten job.result onto the poll payload so callers can use data.character / data.url. */
  function flattenDone(data) {
    if (!data || typeof data !== 'object') return data;
    const r = data.result;
    if (!r || typeof r !== 'object') return data;
    // Always merge result fields (restyle returns character/ok, not url)
    return Object.assign({}, data, r);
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

  const api = {};

  api.pollStudioJob = async function pollStudioJob(jobId, opts) {
    let interval = (opts && opts.intervalMs) || POLL_MS;
    const onProgress = opts && opts.onProgress;
    const startMs = Date.now();
    let deadline = startMs + ((opts && opts.deadlineMs) || DEADLINE_VIDEO_MS);
    let deadlineSet = !!(opts && opts.deadlineMs);

    // Session-only paths (login cookie). Never /api/generation-job (that is for API keys).
    const pollUrls = [
      '/percfectstudios/generation-job/' + encodeURIComponent(jobId),
      '/studios/generation-job/' + encodeURIComponent(jobId),
    ];
    let urlIdx = 0;
    let serverErrorStreak = 0;

    while (Date.now() < deadline) {
      let res;
      let data = {};
      try {
        res = await fetch(pollUrls[urlIdx], {
          credentials: 'same-origin',
          headers: { Accept: 'application/json' },
        });
        try {
          data = await res.json();
        } catch (_e) {
          data = {};
        }
      } catch (_net) {
        await new Promise((r) => setTimeout(r, interval));
        continue;
      }

      // Job not stored yet — normal; keep waiting (do not switch endpoints).
      // Exception: body may already say failed (older servers returned 404 for any
      // payload with an error field — surface that immediately, don't spin forever).
      if (res.status === 404) {
        const st404 = String((data && data.status) || '').toLowerCase();
        if (st404 === 'failed' || st404 === 'error') {
          const errMsg =
            (data && data.error) ||
            (data && data.result && (data.result.error || data.result.message)) ||
            'Generation failed.';
          throw new Error(errMsg);
        }
        serverErrorStreak = 0;
        if (onProgress) onProgress({ status: 'queued' }, 'Starting…');
        await new Promise((r) => setTimeout(r, interval));
        continue;
      }

      if (res.status === 401 || res.status === 403) {
        const msg = String((data && data.error) || '');
        // Never show "API key required" in the website UI
        if (/api key/i.test(msg)) {
          if (urlIdx < pollUrls.length - 1) {
            urlIdx += 1;
            continue;
          }
          throw new Error('Session expired — refresh the page and log in again.');
        }
        throw new Error(msg || 'Log in to continue.');
      }

      if (res.status >= 500) {
        serverErrorStreak += 1;
        if (serverErrorStreak > 3 && urlIdx < pollUrls.length - 1) {
          urlIdx += 1;
          serverErrorStreak = 0;
        }
        await new Promise((r) => setTimeout(r, interval));
        continue;
      }

      if (!res.ok) {
        throw new Error((data && data.error) || ('Job poll failed (' + res.status + ').'));
      }

      serverErrorStreak = 0;
      if (!deadlineSet && data.kind) {
        deadline = Date.now() + deadlineForKind(data.kind);
        deadlineSet = true;
        if (!(opts && opts.intervalMs)) {
          interval = pollIntervalForKind(data.kind);
        }
      }
      if (onProgress) onProgress(data, queueLabel(data));
      // Accept common terminal statuses
      const st = String(data.status || '').toLowerCase();
      if (st === 'failed' || st === 'error') {
        const errMsg =
          data.error ||
          (data.result && (data.result.error || data.result.message)) ||
          'Generation failed.';
        throw new Error(errMsg);
      }
      if (st === 'done' || st === 'completed' || st === 'success') {
        return flattenDone(data);
      }
      // Media payload without a running status → treat as done (proxy edge cases)
      const hasMedia =
        !!(data.url ||
          (Array.isArray(data.urls) && data.urls.length) ||
          (data.result && (data.result.url || (Array.isArray(data.result.urls) && data.result.urls.length))));
      const stillRunning = !st || st === 'queued' || st === 'pending' || st === 'processing' || st === 'running';
      if (hasMedia && !stillRunning) {
        return flattenDone(data);
      }
      await new Promise((r) => setTimeout(r, interval));
    }

    // Deadline hit — never go silent. Tell the user generation stopped and they were not charged.
    const waitedSec = Math.round((Date.now() - startMs) / 1000);
    const waitedMin = Math.max(1, Math.round(waitedSec / 60));
    throw new Error(
      'Timed out after ' +
        waitedMin +
        ' min. Generation stopped. You were not charged. Try again or use a shorter length.'
    );
  };

  api.resolveGenerationResponse = async function resolveGenerationResponse(res, opts) {
    let data;
    try {
      data = await res.json();
    } catch (_e) {
      data = {};
    }
    if (!res.ok) {
      const err = new Error(data.error || 'Generation failed.');
      err.data = data;
      throw err;
    }
    // Support a few ack shapes (async + job_id, or job only)
    const jobId = data.job_id || data.id || (data.job && data.job.id);
    const isAsync = data.async || data.status === 'queued' || data.status === 'pending' || !!data.job_id;
    if (jobId && isAsync) {
      const pollOpts = Object.assign({}, opts || {});
      if (opts && opts.kind && !pollOpts.deadlineMs) {
        pollOpts.deadlineMs = deadlineForKind(opts.kind);
      }
      return api.pollStudioJob(jobId, pollOpts);
    }
    return data;
  };

  api.postQueued = async function postQueued(url, body, opts) {
    const res = await fetch(url, {
      method: 'POST',
      body,
      credentials: 'same-origin',
      headers:
        body instanceof FormData
          ? undefined
          : { 'Content-Type': 'application/json', Accept: 'application/json' },
    });
    return api.resolveGenerationResponse(res, opts);
  };

  api.queueLabel = queueLabel;

  /**
   * Stage-based progress driver (replaces elapsed-seconds counters).
   * Returns an onProgress(data, label) function that fills a bar by job STAGE:
   *   queued/pending ~10% (shows "N ahead" when known), processing 40%→90%
   *   slow creep, saving/done 100%.
   * opts: { bar: el|id, label: el|id, prefix: string }  (all optional)
   * Call the returned fn's .done() on success, .reset() to clear.
   */
  api.makeStageProgress = function makeStageProgress(opts) {
    opts = opts || {};
    const $ = (x) => (typeof x === 'string' ? document.getElementById(x) : x || null);
    let pct = 0;
    function paint(p, text) {
      pct = Math.max(pct, p); // never go backwards
      const bar = $(opts.bar);
      const lab = $(opts.label);
      if (bar) bar.style.width = pct + '%';
      if (lab && text) lab.textContent = (opts.prefix || '') + text;
    }
    function onProgress(data, label) {
      const st = String((data && data.status) || '').toLowerCase();
      if (st === 'queued' || st === 'pending' || !st) {
        paint(10, label || queueLabel(data || {}));
      } else if (st === 'processing' || st === 'running') {
        // slow creep 40 → 90 while the render is actually happening
        const next = pct < 40 ? 40 : Math.min(90, pct + 1.5);
        pct = 0; // allow paint() to take `next` exactly
        paint(next, label || 'Rendering…');
      } else if (st === 'saving') {
        paint(95, 'Saving…');
      } else if (st === 'done' || st === 'completed' || st === 'success') {
        paint(100, 'Done');
      } else {
        paint(Math.min(90, pct || 10), label || 'Working…');
      }
    }
    onProgress.done = function (text) { pct = 0; paint(100, text || 'Done'); };
    onProgress.reset = function () {
      pct = 0;
      const bar = $(opts.bar);
      if (bar) bar.style.width = '0%';
    };
    return onProgress;
  };

  global.PercfectStudioJobs = api;
})(window);
