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
      _speakGen: 0, // invalidate stale speak() so two voices never overlap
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

    function finishSpeak(onEnd, gen) {
      if (gen != null && gen !== api._speakGen) return;
      api.speaking = false;
      killAudio();
      if (opts.onSpeakEnd) opts.onSpeakEnd();
      if (onEnd) onEnd();
      if (api.conversation && api._wantListen && !paused()) scheduleListen(450);
    }

    /**
     * ONE voice only: Grok Ara/Eve via server. Never also fire browser speechSynthesis
     * (that was the dual-voice bug).
     */
    async function speakCloud(clean, onEnd, gen) {
      const payload = {
        text: clean,
        agent: agentName(),
        voice_id: voiceId(),
      };
      let lastErr = null;
      const urls = ttsUrls();
      for (let i = 0; i < urls.length; i++) {
        if (gen !== api._speakGen) return; // superseded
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
          if (gen !== api._speakGen) return;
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
          if (gen !== api._speakGen) return;

          // Hard stop any leftover system voice before Ara plays
          try {
            if (global.speechSynthesis) global.speechSynthesis.cancel();
          } catch (eC) {}
          killAudio();

          const url = URL.createObjectURL(blob);
          api._audioUrl = url;
          const audio = new Audio(url);
          api._audio = audio;
          api.speaking = true;
          if (opts.onSpeakStart) opts.onSpeakStart();

          audio.onended = function () {
            finishSpeak(onEnd, gen);
          };
          audio.onerror = function () {
            if (gen !== api._speakGen) return;
            finishSpeak(function () {
              if (opts.onError) opts.onError("Ara voice playback failed.");
              if (onEnd) onEnd();
            }, gen);
          };
          try {
            await audio.play();
          } catch (playErr) {
            if (gen !== api._speakGen) return;
            finishSpeak(function () {
              if (opts.onError) {
                opts.onError("Could not play Ara voice — click the page once, then try again.");
              }
              if (onEnd) onEnd();
            }, gen);
          }
          return;
        } catch (e) {
          lastErr = e;
        }
      }
      if (gen !== api._speakGen) return;
      api.speaking = false;
      if (opts.onError) {
        opts.onError(
          (lastErr && lastErr.message) ||
            "Ara voice unavailable (server). Check admin login + TTS key."
        );
      }
      if (opts.onSpeakEnd) opts.onSpeakEnd();
      if (onEnd) onEnd();
      if (api.conversation && api._wantListen && !paused()) scheduleListen(600);
    }

    // --- TTS (public) ---
    api.speak = function (text, onEnd) {
      const clean = cleanForSpeech(text);
      if (!clean) {
        if (onEnd) onEnd();
        if (api.conversation && api._wantListen && !paused()) scheduleListen(400);
        return;
      }
      // Bump generation so any in-flight speak is abandoned (no double voice)
      api._speakGen += 1;
      const gen = api._speakGen;

      try {
        if (global.speechSynthesis) global.speechSynthesis.cancel();
      } catch (e0) {}
      try {
        if (api._rec) api._rec.abort();
      } catch (e) {}
      api.listening = false;
      killAudio();
      api.speaking = true;
      if (opts.onSpeakStart) opts.onSpeakStart();
      speakCloud(clean, onEnd, gen);
    };

    api.stopSpeak = function () {
      api._speakGen += 1;
      killAudio();
      try {
        if (global.speechSynthesis) global.speechSynthesis.cancel();
      } catch (e) {}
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
      /**
       * CRITICAL: rec.start() must run in the same user-gesture turn when possible.
       * Waiting on getUserMedia() breaks Chrome mic (gesture lost → silent fail).
       */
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

        // Tear down prior instance without awaiting (onend is detached so no races)
        if (api._rec) {
          try {
            api._rec.onstart = api._rec.onend = api._rec.onerror = api._rec.onresult = null;
          } catch (e0) {}
          try {
            api._rec.abort();
          } catch (e1) {
            try {
              api._rec.stop();
            } catch (e2) {}
          }
          api._rec = null;
        }

        const rec = wireRec(new Ctor());
        api._rec = rec;

        // Start NOW (sync with click) — do not await getUserMedia first
        try {
          rec.start();
        } catch (e) {
          // Already started or not ready — one retry after old instance settles
          setTimeout(function () {
            if (paused() || !api._wantListen) return;
            try {
              if (api._rec !== rec) return;
              rec.start();
            } catch (e2) {
              // Last resort: brand-new instance
              try {
                const rec2 = wireRec(new Ctor());
                api._rec = rec2;
                rec2.start();
              } catch (e3) {
                if (opts.onError) {
                  opts.onError(
                    "Mic won't start. Use Chrome/Edge, allow Microphone in the address bar, then click Talk again."
                  );
                }
              }
            }
          }, 350);
        }
      };
      api.stopListen = function () {
        api._wantListen = false;
        clearRestart();
        if (api._rec) {
          try {
            api._rec.onstart = api._rec.onend = api._rec.onerror = api._rec.onresult = null;
          } catch (e0) {}
          try {
            api._rec.abort();
          } catch (e) {
            try {
              api._rec.stop();
            } catch (e2) {}
          }
          api._rec = null;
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
        // Re-listen after TTS is NOT a user gesture — still works once permission was granted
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
