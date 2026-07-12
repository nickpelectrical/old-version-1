/**
 * Vanessa voice layer — speech-to-text + text-to-speech + conversation loop.
 * Browser APIs only. Chrome/Edge best.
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

  function pickVoice() {
    const voices = global.speechSynthesis ? global.speechSynthesis.getVoices() : [];
    if (!voices.length) return null;
    const prefer = [
      /samantha/i,
      /karen/i,
      /moira/i,
      /female/i,
      /zira/i,
      /google us english/i,
      /en-us/i,
      /en-gb/i,
    ];
    for (let i = 0; i < prefer.length; i++) {
      const v = voices.find(function (x) {
        return prefer[i].test(x.name) || prefer[i].test(x.lang);
      });
      if (v) return v;
    }
    const en = voices.find(function (x) {
      return (x.lang || "").toLowerCase().indexOf("en") === 0;
    });
    return en || voices[0];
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
      ttsSupported: !!(global.speechSynthesis && global.SpeechSynthesisUtterance),
      listening: false,
      speaking: false,
      conversation: false,
      _rec: null,
      _wantListen: false,
      _base: "",
      _restartTimer: null,
    };

    function paused() {
      return !!(opts.isPaused && opts.isPaused());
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

    // --- TTS ---
    api.speak = function (text, onEnd) {
      if (!api.ttsSupported) {
        if (onEnd) onEnd();
        if (api.conversation && api._wantListen && !paused()) scheduleListen(400);
        return;
      }
      const clean = cleanForSpeech(text);
      if (!clean) {
        if (onEnd) onEnd();
        if (api.conversation && api._wantListen && !paused()) scheduleListen(400);
        return;
      }
      try {
        global.speechSynthesis.cancel();
      } catch (e) {}
      // Don't listen over her voice
      try {
        if (api._rec) api._rec.abort();
      } catch (e2) {}
      api.listening = false;

      const u = new global.SpeechSynthesisUtterance(clean);
      u.rate = opts.rate != null ? opts.rate : 1.02;
      u.pitch = opts.pitch != null ? opts.pitch : 1.05;
      u.volume = 1;
      const v0 = pickVoice();
      if (v0) u.voice = v0;
      api.speaking = true;
      if (opts.onSpeakStart) opts.onSpeakStart();
      u.onend = function () {
        api.speaking = false;
        if (opts.onSpeakEnd) opts.onSpeakEnd();
        if (onEnd) onEnd();
        if (api.conversation && api._wantListen && !paused()) {
          scheduleListen(450);
        }
      };
      u.onerror = function () {
        api.speaking = false;
        if (opts.onSpeakEnd) opts.onSpeakEnd();
        if (onEnd) onEnd();
        if (api.conversation && api._wantListen && !paused()) {
          scheduleListen(600);
        }
      };
      const run = function () {
        try {
          // Chrome: resume synthesis if it got stuck
          try {
            global.speechSynthesis.resume();
          } catch (eR) {}
          global.speechSynthesis.speak(u);
        } catch (e) {
          api.speaking = false;
          if (onEnd) onEnd();
        }
      };
      if (global.speechSynthesis.getVoices().length) run();
      else {
        global.speechSynthesis.onvoiceschanged = function () {
          const v = pickVoice();
          if (v) u.voice = v;
          run();
        };
        setTimeout(run, 250);
      }
    };

    api.stopSpeak = function () {
      try {
        global.speechSynthesis.cancel();
      } catch (e) {}
      api.speaking = false;
    };

    // --- STT ---
    if (Ctor) {
      const rec = new Ctor();
      rec.continuous = false;
      rec.interimResults = true;
      rec.lang = opts.lang || "en-US";
      rec.maxAlternatives = 1;
      api._rec = rec;

      rec.onstart = function () {
        api.listening = true;
        if (opts.onListenStart) opts.onListenStart();
      };
      rec.onend = function () {
        api.listening = false;
        if (opts.onListenEnd) opts.onListenEnd();
        // Chrome often ends after one phrase — re-arm in Talk mode if still waiting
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
        if (err === "not-allowed") {
          msg = "Mic blocked — allow microphone for this site (Chrome/Edge).";
        } else if (err === "network") {
          msg = "Speech network error — check connection and try Talk again.";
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
          // Hold mic restarts until chat/TTS done
          if (api.conversation) {
            api._wantListen = false;
            clearRestart();
          }
          opts.onFinal(said);
        }
      };

      api.startListen = function () {
        if (paused()) return;
        if (api.speaking) api.stopSpeak();
        clearRestart();
        api._wantListen = true;
        api._gotFinal = false;
        // In conversation mode, each turn is a clean utterance (not append)
        if (api.conversation) {
          api._base = "";
        } else {
          api._base = (opts.getInputText && opts.getInputText()) || "";
          if (api._base && !/\s$/.test(api._base)) api._base += " ";
        }
        try {
          rec.start();
        } catch (e) {
          try {
            rec.abort();
          } catch (eA) {}
          setTimeout(function () {
            if (paused() || !api._wantListen) return;
            try {
              rec.start();
            } catch (e2) {
              if (opts.onError) opts.onError("Could not start mic — click Talk again.");
            }
          }, 250);
        }
      };
      api.stopListen = function () {
        api._wantListen = false;
        clearRestart();
        try {
          rec.abort();
        } catch (e) {
          try {
            rec.stop();
          } catch (e2) {}
        }
        api.listening = false;
      };
      api.toggleListen = function () {
        if (api.listening) api.stopListen();
        else api.startListen();
      };
      /** After chat reply — allow Talk mode to listen again */
      api.armConversationListen = function () {
        if (!api.conversation) return;
        api._wantListen = true;
        if (!api.speaking && !paused()) scheduleListen(350);
      };
    } else {
      api.startListen = api.stopListen = api.toggleListen = api.armConversationListen = function () {
        if (opts.onError) {
          opts.onError("Speech-to-text not supported — use Chrome/Edge.");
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

  if (global.speechSynthesis) {
    try {
      global.speechSynthesis.getVoices();
    } catch (e) {}
  }

  global.VanessaVoice = {
    create: createVoice,
    cleanForSpeech: cleanForSpeech,
    sttSupported: !!getRecognitionCtor(),
    ttsSupported: !!(global.speechSynthesis && global.SpeechSynthesisUtterance),
  };
})(typeof window !== "undefined" ? window : this);
