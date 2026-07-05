(function () {
  var sent = new Set();

  function emitUrl(url) {
    if (!url || sent.has(url)) return;
    if (url.indexOf("/lib/") !== -1 || url.indexOf("favicon") !== -1) return;
    if (!/^https?:\/\//i.test(url)) return;
    sent.add(url);
    try {
      window.parent.postMessage({ type: "percfect-studio-image", url: url }, "*");
    } catch (e) {}
  }

  function scanDom() {
    document.querySelectorAll("img[src]").forEach(function (img) {
      var src = img.src || "";
      if (src.startsWith("http")) emitUrl(src);
      else if (src.startsWith("blob:")) {
        fetch(src).then(function (r) { return r.blob(); }).then(function (b) {
          var rd = new FileReader();
          rd.onload = function () {
            try {
              window.parent.postMessage({ type: "percfect-studio-blob", data: rd.result }, "*");
            } catch (e) {}
          };
          rd.readAsDataURL(b);
        }).catch(function () {});
      }
    });
  }

  function harvestText(text) {
    if (!text || text.length < 20) return;
    var re = /https?:\/\/(?:user-uploads\.perchance\.org|image-generation\.perchance\.org|user\.uploads\.dev)[^\s"'<>\\]*/gi;
    var m;
    while ((m = re.exec(text))) emitUrl(m[0].replace(/[\\,]+$/, ""));
  }

  function wrapGenerateImage() {
    if (typeof window.generateImage !== "function") return;
    if (window.generateImage._percfectWrapped) return;
    var orig = window.generateImage;
    window.generateImage = function () {
      var p = orig.apply(this, arguments);
      if (p && typeof p.then === "function") {
        return p.then(function (url) {
          if (typeof url === "string") emitUrl(url);
          return url;
        });
      }
      return p;
    };
    window.generateImage._percfectWrapped = true;
  }

  var origFetch = window.fetch;
  if (origFetch) {
    window.fetch = function () {
      return origFetch.apply(this, arguments).then(function (res) {
        try { res.clone().text().then(harvestText).catch(function () {}); } catch (e) {}
        return res;
      });
    };
  }

  var XO = XMLHttpRequest.prototype.open;
  var XS = XMLHttpRequest.prototype.send;
  XMLHttpRequest.prototype.open = function () { return XO.apply(this, arguments); };
  XMLHttpRequest.prototype.send = function () {
    this.addEventListener("load", function () {
      try { harvestText(this.responseText || ""); } catch (e) {}
    });
    return XS.apply(this, arguments);
  };

  function onGenerateClick() {
    wrapGenerateImage();
    [2000, 5000, 10000, 20000, 35000, 50000, 75000, 100000, 130000, 160000].forEach(function (ms) {
      setTimeout(function () { wrapGenerateImage(); scanDom(); }, ms);
    });
  }

  document.addEventListener("click", function (e) {
    var t = e.target;
    if (!t) return;
    var btn = t.id === "generateBtn" ? t : (t.closest ? t.closest("#generateBtn") : null);
    if (!btn && t.tagName === "BUTTON" && /generate/i.test(t.textContent || "")) btn = t;
    if (btn) onGenerateClick();
  }, true);

  var obs = new MutationObserver(function () {
    wrapGenerateImage();
    scanDom();
  });
  obs.observe(document.documentElement, {
    childList: true, subtree: true, attributes: true, attributeFilter: ["src", "style"]
  });

  setInterval(function () {
    wrapGenerateImage();
    scanDom();
  }, 2500);
})();