/**
 * Percfect Productions chrome: site logo, playlist, library → drop videos in.
 */
(function () {
  function fixLogo() {
    var header = document.querySelector("header");
    if (!header || header.dataset.percfectLogo === "1") return;
    var link = header.querySelector('a[aria-label]');
    var brand = link || header.firstElementChild;
    if (!brand) return;
    brand.innerHTML =
      '<img src="/static/layouts/percfect-site/home/logo-clear.png" alt="PERCFECT STUDIOS" ' +
      'style="height:40px;width:auto;max-width:200px;object-fit:contain;display:block" ' +
      'onerror="this.src=\'/static/assets/brand/logo_percfect_studios.jpg\'" />';
    header.dataset.percfectLogo = "1";
  }

  async function importVideosFromUrls(items) {
    var files = [];
    for (var i = 0; i < items.length; i++) {
      var it = items[i];
      var url = it.url || it.src || it.video_url || it.file_url;
      if (!url) continue;
      try {
        var res = await fetch(url, { credentials: "same-origin" });
        if (!res.ok) throw new Error("fetch " + res.status);
        var blob = await res.blob();
        var name = it.name || it.fileName || it.title || "clip-" + (i + 1) + ".mp4";
        if (!/\.(mp4|webm|mov|m4v|mkv)$/i.test(name)) name += ".mp4";
        files.push(new File([blob], name, { type: blob.type || "video/mp4" }));
      } catch (e) {
        console.warn("library video import failed", e);
      }
    }
    if (!files.length) return false;
    var root = document.querySelector(".flex.h-dvh") || document.getElementById("app");
    if (!root) return false;
    var dt = new DataTransfer();
    files.forEach(function (f) {
      dt.items.add(f);
    });
    root.dispatchEvent(
      new DragEvent("drop", { bubbles: true, cancelable: true, dataTransfer: dt })
    );
    return true;
  }

  function wireLibrary() {
    // Ensure FAB exists (sidebar script creates it); swap icon to spinning crownp
    function styleFab() {
      var fab = document.getElementById("user-lib-fab");
      if (!fab) return;
      var img = fab.querySelector("img");
      if (img && img.src.indexOf("crownp") < 0) {
        img.src = "/static/layouts/percfect-site/home/crownp.png";
        img.onerror = function () {
          this.src = "/static/assets/brand/library_fab_crownp.png";
        };
      }
    }
    styleFab();
    setInterval(styleFab, 1500);

    // When user picks a video in library, import into Productions
    window.addEventListener("percfect:library-use", function (ev) {
      var d = (ev && ev.detail) || {};
      var kind = d.kind || d.type || "";
      var url = d.url || d.src || d.video_url || d.file_url;
      if (!url) return;
      if (String(kind).indexOf("video") < 0 && !/\.(mp4|webm|mov)(\?|$)/i.test(url)) return;
      importVideosFromUrls([d]).then(function (ok) {
        if (!ok) console.warn("Could not import library video");
      });
    });

    // Also hook common library select callbacks if exposed
    var prev = window.percfectLibraryOnSelect;
    window.percfectLibraryOnSelect = function (item) {
      if (prev) try { prev(item); } catch (e) {}
      if (!item) return;
      var url = item.url || item.src || item.video_url;
      var kind = item.kind || item.type || "";
      if (url && (String(kind).indexOf("video") >= 0 || /\.(mp4|webm|mov)(\?|$)/i.test(url))) {
        importVideosFromUrls([item]);
      }
    };
  }

  function boot() {
    fixLogo();
    // Re-run logo fix after React paints header
    var n = 0;
    var t = setInterval(function () {
      fixLogo();
      if (++n > 20) clearInterval(t);
    }, 250);
    wireLibrary();
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
