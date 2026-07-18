/**
 * Boot world group chat on Field / Colosseum boards.
 * Requires world_group_chat.js loaded first (or loads it).
 * Full crew seats; session-info for login username.
 */
(function (global) {
  'use strict';
  var FULL_SEATS = [
    'Voltage', 'Ashley', 'Vanessa', 'Sal', 'Mira', 'Rook', 'Vex', 'Moss', 'Knox',
    'FrontStreet', 'Photos', 'Arena', 'BuildCrew', 'Ops', 'CodeMaster',
  ];
  var CHAT_JS = '/static/js/world_group_chat.js?v=3';

  function ensureChatJs() {
    return new Promise(function (resolve, reject) {
      if (global.PercfectWorldChat && global.PercfectWorldChat.mount) {
        resolve();
        return;
      }
      if (document.querySelector('script[src*="world_group_chat.js"]')) {
        // script tag present but not ready yet
        var n = 0;
        var t = setInterval(function () {
          n += 1;
          if (global.PercfectWorldChat && global.PercfectWorldChat.mount) {
            clearInterval(t);
            resolve();
          } else if (n > 40) {
            clearInterval(t);
            reject(new Error('world_group_chat timeout'));
          }
        }, 100);
        return;
      }
      var s = document.createElement('script');
      s.src = CHAT_JS;
      s.async = true;
      s.onload = function () { resolve(); };
      s.onerror = function () { reject(new Error('chat js load fail')); };
      document.head.appendChild(s);
    });
  }

  function ensureRoot(opts) {
    opts = opts || {};
    var root = document.getElementById('wgc-root');
    if (!root) {
      root = document.createElement('div');
      root.id = 'wgc-root';
      root.className = 'wgc-root';
      root.setAttribute('data-world-chat', '');
      root.setAttribute('data-room', opts.room || '3d');
      document.body.appendChild(root);
    }
    return root;
  }

  function mountWithSession(opts) {
    opts = opts || {};
    ensureChatJs()
      .then(function () {
        if (!global.PercfectWorldChat || !global.PercfectWorldChat.mount) return;
        var root = ensureRoot(opts);
        if (root.querySelector('#wgc-feed')) return; // already mounted
        var title = opts.title || 'World chat';
        var subtitle = opts.subtitle || 'real agents · @name to call one';
        var seats = opts.seats || FULL_SEATS;

        function doMount(logged, name) {
          if (root.querySelector('#wgc-feed')) return;
          PercfectWorldChat.mount({
            el: root,
            room: opts.room || '3d',
            seats: seats,
            loggedIn: !!logged,
            username: name || '',
            title: title,
            subtitle: subtitle,
          });
        }

        fetch('/percfectstudios/session-info', {
          credentials: 'same-origin',
          headers: { Accept: 'application/json' },
        })
          .then(function (r) { return r.json(); })
          .then(function (d) {
            var logged = !!(d && (d.logged_in || d.username || d.user_id || d.is_admin));
            var name = (d && (d.username || d.name || d.email)) || '';
            doMount(logged, name);
          })
          .catch(function () { doMount(false, ''); });
      })
      .catch(function (e) { console.warn('[world-chat-boot]', e); });
  }

  function autoFromPath() {
    var path = (global.location && global.location.pathname) || '';
    if (/agent-field/i.test(path)) {
      mountWithSession({
        title: 'Field chat',
        subtitle: 'real agents · @name to call one',
      });
      return;
    }
    if (/colosseum/i.test(path)) {
      var root = document.getElementById('wgc-root');
      // Remount if page used old chat js without agent_replies UI
      if (root && !root.querySelector('#wgc-feed')) {
        mountWithSession({
          title: 'Colosseum chat',
          subtitle: 'full crew · everyone here',
        });
      }
    }
  }

  global.PercfectWorldChatBoards = {
    mountWithSession: mountWithSession,
    FULL_SEATS: FULL_SEATS,
    autoFromPath: autoFromPath,
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', autoFromPath);
  } else {
    autoFromPath();
  }
})(typeof window !== 'undefined' ? window : this);
