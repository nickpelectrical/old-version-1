/**
 * Vanessa voice layer — speech-to-text + text-to-speech + conversation loop.
 * Browser APIs only (no extra API cost). Chrome/Edge best.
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
    // Prefer English female-ish voices when available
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
    // Drop machine markers / code fences for spoken reply
    t = t.replace(/\[PASS_TO_SAL\][\s\S]*$/i, "");
    t = t.replace(/###\s*BUILD_TASK[\s\S]*$/i, "");
    t = t.replace(/```[\s\S]*?```/g, " ");
    t = t.replace(/\[Page context[\s\S]*$/i, "");
    t = t.replace(/model:\s*[^\n]+/gi, "");
    t = t.replace(/\*\*?/g, "");
    t = t.replace(/\s+/g, " ").trim();
    // Cap spoken length so she doesn't monologue forever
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
    };

    // --- TTS ---
    api.speak = function (text, onEnd) {
      if (!api.ttsSupported) {
        if (onEnd) onEnd();
        return;
      }
      const clean = cleanForSpeech(text);
      if (!clean) {
        if (onEnd) onEnd();
        return;
      }
      try {
        global.speechSynthesis.cancel();
      } catch (e) {}
      const u = new global.SpeechSynthesisUtterance(clean);
      u.rate = opts.rate != null ? opts.rate : 1.02;
      u.pitch = opts.pitch != null ? opts.pitch : 1.05;
      u.volume = 1;
      const voice = pickVoice();
      if (voice) u.voice = voice;
      api.speaking = true;
      if (opts.onSpeakStart) opts.onSpeakStart();
      u.onend = function () {
        api.speaking = false;
        if (opts.onSpeakEnd) opts.onSpeakEnd();
        if (onEnd) onEnd();
        // Conversation mode: listen again after she finishes talking
        if (api.conversation && api._wantListen !== false) {
          setTimeout(function () {
            if (api.conversation) api.startListen();
          }, 350);
        }
      };
      u.onerror = function () {
        api.speaking = false;
        if (opts.onSpeakEnd) opts.onSpeakEnd();
        if (onEnd) onEnd();
      };
      // Chrome sometimes needs voices loaded async
      const run = function () {
        try {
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
      };
      rec.onerror = function (ev) {
        const err = (ev && ev.error) || "speech_error";
        api.listening = false;
        if (err === "aborted" || err === "no-speech") {
          if (opts.onListenEnd) opts.onListenEnd();
          // In conversation mode, gently re-listen after silence
          if (api.conversation && err === "no-speech") {
            setTimeout(function () {
              if (api.conversation && !api.speaking) api.startListen();
            }, 600);
          }
          return;
        }
        let msg = "Mic: " + err;
        if (err === "not-allowed") {
          msg = "Mic blocked — allow microphone for this site.";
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
          const said = final.trim();
          opts.onFinal(said);
        }
      };

      api.startListen = function () {
        if (api.speaking) api.stopSpeak();
        api._wantListen = true;
        api._base = (opts.getInputText && opts.getInputText()) || "";
        if (api._base && !/\s$/.test(api._base)) api._base += " ";
        try {
          rec.start();
        } catch (e) {
          try {
            rec.stop();
            setTimeout(function () {
              try {
                rec.start();
              } catch (e2) {
                if (opts.onError) opts.onError("Could not start mic.");
              }
            }, 200);
          } catch (e3) {
            if (opts.onError) opts.onError("Could not start mic.");
          }
        }
      };
      api.stopListen = function () {
        api._wantListen = false;
        try {
          rec.stop();
        } catch (e) {}
        api.listening = false;
      };
      api.toggleListen = function () {
        if (api.listening) api.stopListen();
        else api.startListen();
      };
    } else {
      api.startListen = api.stopListen = api.toggleListen = function () {
        if (opts.onError) {
          opts.onError("Speech-to-text not supported — use Chrome/Edge.");
        }
      };
    }

    api.setConversation = function (on) {
      api.conversation = !!on;
      if (!api.conversation) {
        api.stopListen();
      }
    };

    api.stopAll = function () {
      api.conversation = false;
      api.stopListen();
      api.stopSpeak();
    };

    return api;
  }

  // Warm voices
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
