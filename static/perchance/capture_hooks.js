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
    var re = /https?:\/\/(?:user-uploads\.perchance\.org|image-generation\.perchance\.org)[^\s"'<>\\]*/gi;
    var m;
    while ((m = re.exec(text))) emitUrl(m[0].replace(/[\\,]+$/, ""));
  }
  var origFetch = window.fetch;
  if (origFetch) {
    window.fetch = function () {
      return origFetch.apply(this, arguments).then(function (res) {
        try {
          res.clone().text().then(harvestText).catch(function () {});
        } catch (e) {}
        return res;
      });
    };
  }
  var XO = XMLHttpRequest.prototype.open;
  var XS = XMLHttpRequest.prototype.send;
  XMLHttpRequest.prototype.open = function (m, url) { this._percfectUrl = url; return XO.apply(this, arguments); };
  XMLHttpRequest.prototype.send = function () {
    this.addEventListener("load", function () {
      try { harvestText(this.responseText || ""); } catch (e) {}
    });
    return XS.apply(this, arguments);
  };
  document.addEventListener("click", function (e) {
    var t = e.target;
    if (!t) return;
    var btn = t.id === "generateBtn" ? t : (t.closest ? t.closest("#generateBtn") : null);
    if (!btn && t.tagName === "BUTTON" && (t.textContent || "").indexOf("Generate") >= 0) btn = t;
    if (btn) {
      setTimeout(scanDom, 3000);
      setTimeout(scanDom, 8000);
      setTimeout(scanDom, 20000);
      setTimeout(scanDom, 45000);
    }
  }, true);
  var obs = new MutationObserver(scanDom);
  obs.observe(document.documentElement, { childList: true, subtree: true, attributes: true, attributeFilter: ["src", "style"] });
  setInterval(scanDom, 2000);
})();