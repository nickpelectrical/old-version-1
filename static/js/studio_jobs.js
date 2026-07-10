/**
 * Async studio jobs — Viggle-style: instant ack, background render, poll for result.
 * Supports up to 5 parallel generations server-side; others queue fairly.
 */
(function (global) {
  const POLL_MS = 2000;
  const DEADLINE_MS = 600000;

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
    const deadline = Date.now() + ((opts && opts.deadlineMs) || DEADLINE_MS);
    const onProgress = opts && opts.onProgress;

    while (Date.now() < deadline) {
      const res = await fetch('/percfectstudios/generation-job/' + encodeURIComponent(jobId), {
        credentials: 'same-origin',
        headers: { Accept: 'application/json' },
      });
      let data;
      try { data = await res.json(); } catch (_e) { data = {}; }
      if (!res.ok) throw new Error(data.error || 'Job poll failed.');
      if (onProgress) onProgress(data, queueLabel(data));
      if (data.status === 'done') return data;
      if (data.status === 'failed') throw new Error(data.error || 'Generation failed.');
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

  global.PercfectStudioJobs = { pollStudioJob, resolveGenerationResponse, queueLabel };
})(window);