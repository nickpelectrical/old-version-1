/**
 * Vanessa / Mira voice — mic STT + Grok Ara/Eve TTS (server) + conversation loop.
 * STT: browser SpeechRecognition (Chrome/Edge).
 * TTS: xAI Ara (Vanessa) / Eve (Mira) via /studios/support/tts — not robotic system voices.
 */
(function (global) {
  "use strict";

  function getRecognitionCtor() {
    return (
      global.SpeechRecognition ||
      global.webkitSpeechRecognition ||
      global.mozSpeechRecognition ||
      null
    );
  }

  function cleanForSpeech(text) {
    if (!text) return "";
    let t = String(text);
    t = t.replace(/\[PASS_TO_SAL\][\s\S]*$/i, "");
    t = t.replace(/###\s*BUILD_TASK[\s\S]*$/i, "");
    t = t.replace(/```[\s\S]*?```/g, " ");
    t = t.replace(/\[Page context[\s\S]*$/i, "");
    t = t.replace(/\[VOICE MODE\][\s\S]*$/i, "");
    t = t.replace(/model:\s*[^\n]+/gi, "");
    t = t.replace(/\*\*?/g, "");
    t = t.replace(/\s+/g, " ").trim();
    if (t.length > 900) t = t.slice(0, 900) + "…";
    return t;
  }

  function createVoice(opts) {
    opts = opts || {};
    const Ctor = getRecognitionCtor();
    const api = {
      sttSupported: !!Ctor,
      // Cloud TTS preferred; browser fallback only if API fails
      ttsSupported: true,
      listening: false,
      speaking: false,
      conversation: false,
      _rec: null,
      _wantListen: false,
      _base: "",
      _restartTimer: null,
      _audio: null,
      _audioUrl: null,
      _gotFinal: false,
    };

    function paused() {
      return !!(opts.isPaused && opts.isPaused());
    }

    function ttsUrls() {
      return [
        "/studios/support/tts",
        "/percfectstudios/support/tts",
        "/api/support/tts",
      ];
    }

    function voiceId() {
      if (opts.getVoiceId) return opts.getVoiceId() || "ara";
      return opts.voiceId || "ara";
    }

    function agentName() {
      if (opts.getAgent) return opts.getAgent() || "vanessa";
      return "vanessa";
    }

    function clearRestart() {
      if (api._restartTimer) {
        clearTimeout(api._restartTimer);
        api._restartTimer = null;
      }
    }

    function scheduleListen(ms) {
      clearRestart();
      api._restartTimer = setTimeout(function () {
        api._restartTimer = null;
        if (!api.conversation || !api._wantListen) return;
        if (api.speaking || paused()) return;
        api.startListen();
      }, ms || 400);
    }

    function killAudio() {
      if (api._audio) {
        try {
          api._audio.pause();
          api._audio.src = "";
        } catch (e) {}
        api._audio = null;
      }
      if (api._audioUrl) {
        try {
          URL.revokeObjectURL(api._audioUrl);
        } catch (e2) {}
        api._audioUrl = null;
      }
      try {
        if (global.speechSynthesis) global.speechSynthesis.cancel();
      } catch (e3) {}
    }

    function speakBrowserFallback(clean, onEnd) {
      if (!(global.speechSynthesis && global.SpeechSynthesisUtterance)) {
        if (onEnd) onEnd();
        if (api.conversation && api._wantListen && !paused()) scheduleListen(400);
        return;
      }
      const u = new global.SpeechSynthesisUtterance(clean);
      u.rate = 1.0;
      u.pitch = 1.05;
      api.speaking = true;
      if (opts.onSpeakStart) opts.onSpeakStart();
      u.onend = u.onerror = function () {
        api.speaking = false;
        if (opts.onSpeakEnd) opts.onSpeakEnd();
        if (onEnd) onEnd();
        if (api.conversation && api._wantListen && !paused()) scheduleListen(450);
      };
      try {
        global.speechSynthesis.speak(u);
      } catch (e) {
        api.speaking = false;
        if (onEnd) onEnd();
      }
    }

    async function speakCloud(clean, onEnd) {
      const payload = {
        text: clean,
        agent: agentName(),
        voice_id: voiceId(),
      };
      let lastErr = null;
      const urls = ttsUrls();
      for (let i = 0; i < urls.length; i++) {
        try {
          const res = await fetch(urls[i], {
            method: "POST",
            credentials: "same-origin",
            headers: {
              "Content-Type": "application/json",
              Accept: "audio/mpeg, application/json",
            },
            body: JSON.stringify(payload),
          });
          if (res.status === 404 && i < urls.length - 1) continue;
          if (!res.ok) {
            const errJ = await res.json().catch(function () {
              return {};
            });
            lastErr = new Error(errJ.error || "TTS HTTP " + res.status);
            if (res.status === 404 || res.status === 503) continue;
            throw lastErr;
          }
          const ct = (res.headers.get("content-type") || "").toLowerCase();
          if (ct.indexOf("json") >= 0) {
            const errJ = await res.json().catch(function () {
              return {};
            });
            throw new Error(errJ.error || "TTS returned JSON error");
          }
          const blob = await res.blob();
          if (!blob || blob.size < 100) throw new Error("Empty audio");
          killAudio();
          const url = URL.createObjectURL(blob);
          api._audioUrl = url;
          const audio = new Audio(url);
          api._audio = audio;
          api.speaking = true;
          if (opts.onSpeakStart) opts.onSpeakStart();
          audio.onended = function () {
            api.speaking = false;
            killAudio();
            if (opts.onSpeakEnd) opts.onSpeakEnd();
            if (onEnd) onEnd();
            if (api.conversation && api._wantListen && !paused()) scheduleListen(450);
          };
          audio.onerror = function () {
            api.speaking = false;
            killAudio();
            if (opts.onSpeakEnd) opts.onSpeakEnd();
            // Fall back to browser voice once
            speakBrowserFallback(clean, onEnd);
          };
          try {
            await audio.play();
          } catch (playErr) {
            api.speaking = false;
            killAudio();
            speakBrowserFallback(clean, onEnd);
          }
          return;
        } catch (e) {
          lastErr = e;
        }
      }
      // All cloud paths failed → browser fallback (robotic but better than silence)
      if (opts.onError) {
        opts.onError(
          (lastErr && lastErr.message) || "Ara voice unavailable — using device voice"
        );
      }
      speakBrowserFallback(clean, onEnd);
    }

    // --- TTS (public) ---
    api.speak = function (text, onEnd) {
      const clean = cleanForSpeech(text);
      if (!clean) {
        if (onEnd) onEnd();
        if (api.conversation && api._wantListen && !paused()) scheduleListen(400);
        return;
      }
      // Don't listen over speech
      try {
        if (api._rec) api._rec.abort();
      } catch (e) {}
      api.listening = false;
      killAudio();
      speakCloud(clean, onEnd);
    };

    api.stopSpeak = function () {
      killAudio();
      api.speaking = false;
    };

    // --- STT: fresh Recognition each start (fixes "mic unavailable" after agent switch) ---
    function wireRec(rec) {
      rec.continuous = false;
      rec.interimResults = true;
      rec.lang = opts.lang || "en-US";
      rec.maxAlternatives = 1;

      rec.onstart = function () {
        api.listening = true;
        if (opts.onListenStart) opts.onListenStart();
      };
      rec.onend = function () {
        api.listening = false;
        if (opts.onListenEnd) opts.onListenEnd();
        if (
          api.conversation &&
          api._wantListen &&
          !api.speaking &&
          !paused() &&
          !api._gotFinal
        ) {
          scheduleListen(500);
        }
        api._gotFinal = false;
      };
      rec.onerror = function (ev) {
        const err = (ev && ev.error) || "speech_error";
        api.listening = false;
        if (err === "aborted") {
          if (opts.onListenEnd) opts.onListenEnd();
          return;
        }
        if (err === "no-speech") {
          if (opts.onListenEnd) opts.onListenEnd();
          if (api.conversation && api._wantListen && !api.speaking && !paused()) {
            scheduleListen(700);
          }
          return;
        }
        let msg = "Mic: " + err;
        if (err === "not-allowed" || err === "service-not-allowed") {
          msg =
            "Mic blocked — click the lock icon in the address bar → allow Microphone for this site, then hit Talk again.";
        } else if (err === "network") {
          msg = "Speech network error — check connection (Chrome needs online STT).";
        } else if (err === "audio-capture") {
          msg = "No mic found — plug in a mic or check system sound settings.";
        }
        if (opts.onError) opts.onError(msg);
        if (opts.onListenEnd) opts.onListenEnd();
      };
      rec.onresult = function (ev) {
        let interim = "";
        let final = "";
        for (let i = ev.resultIndex; i < ev.results.length; i++) {
          const r = ev.results[i];
          const tx = (r[0] && r[0].transcript) || "";
          if (r.isFinal) final += tx;
          else interim += tx;
        }
        if (opts.onPartial) {
          opts.onPartial({
            final: final.trim(),
            interim: interim.trim(),
            base: api._base,
          });
        }
        if (final.trim() && opts.onFinal) {
          api._gotFinal = true;
          const said = final.trim();
          if (api.conversation) {
            api._wantListen = false;
            clearRestart();
          }
          opts.onFinal(said);
        }
      };
      return rec;
    }

    if (Ctor) {
      api.startListen = function () {
        if (paused()) return;
        if (api.speaking) api.stopSpeak();
        clearRestart();
        api._wantListen = true;
        api._gotFinal = false;
        if (api.conversation) {
          api._base = "";
        } else {
          api._base = (opts.getInputText && opts.getInputText()) || "";
          if (api._base && !/\s$/.test(api._base)) api._base += " ";
        }

        // Kill any prior instance so Mira/Vanessa switch doesn't leave a dead mic
        try {
          if (api._rec) api._rec.abort();
        } catch (e) {}

        const rec = wireRec(new Ctor());
        api._rec = rec;

        // Explicit permission first → clearer errors than raw SpeechRecognition
        const startRec = function () {
          try {
            rec.start();
          } catch (e) {
            setTimeout(function () {
              if (paused() || !api._wantListen) return;
              try {
                rec.start();
              } catch (e2) {
                if (opts.onError) {
                  opts.onError(
                    "Could not start mic — use Chrome/Edge, allow microphone, try Talk again."
                  );
                }
              }
            }, 280);
          }
        };

        if (global.navigator && navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
          navigator.mediaDevices
            .getUserMedia({ audio: true })
            .then(function (stream) {
              try {
                stream.getTracks().forEach(function (t) {
                  t.stop();
                });
              } catch (eS) {}
              startRec();
            })
            .catch(function (err) {
              const name = (err && err.name) || "";
              if (name === "NotAllowedError" || name === "PermissionDeniedError") {
                if (opts.onError) {
                  opts.onError(
                    "Mic blocked — allow Microphone for this site, then Talk again."
                  );
                }
                return;
              }
              // Still try SpeechRecognition (some browsers deny getUserMedia but allow STT)
              startRec();
            });
        } else {
          startRec();
        }
      };
      api.stopListen = function () {
        api._wantListen = false;
        clearRestart();
        try {
          if (api._rec) api._rec.abort();
        } catch (e) {
          try {
            if (api._rec) api._rec.stop();
          } catch (e2) {}
        }
        api.listening = false;
      };
      api.toggleListen = function () {
        if (api.listening) api.stopListen();
        else api.startListen();
      };
      api.armConversationListen = function () {
        if (!api.conversation) return;
        api._wantListen = true;
        if (!api.speaking && !paused()) scheduleListen(350);
      };
    } else {
      api.startListen = api.stopListen = api.toggleListen = api.armConversationListen = function () {
        if (opts.onError) {
          opts.onError(
            "Speech-to-text needs Chrome or Edge (Safari/Firefox often block the mic API)."
          );
        }
      };
    }

    api.setConversation = function (on) {
      api.conversation = !!on;
      if (!api.conversation) {
        api.stopListen();
      } else {
        api._wantListen = true;
      }
    };

    api.stopAll = function () {
      api.conversation = false;
      api.stopListen();
      api.stopSpeak();
    };

    return api;
  }

  global.VanessaVoice = {
    create: createVoice,
    cleanForSpeech: cleanForSpeech,
    sttSupported: !!getRecognitionCtor(),
    ttsSupported: true,
  };
})(typeof window !== "undefined" ? window : this);
