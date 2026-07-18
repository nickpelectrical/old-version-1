/**
 * Boot world group chat on Field / Colosseum boards.
 * Requires world_group_chat.js loaded first.
 * Full crew seats; session-info for login username.
 */
(function (global) {
  'use strict';
  var FULL_SEATS = [
    'Voltage', 'Ashley', 'Vanessa', 'Sal', 'Mira', 'Rook', 'Vex', 'Moss', 'Knox',
    'FrontStreet', 'Photos', 'Arena', 'BuildCrew', 'Ops', 'CodeMaster',
  ];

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
    if (!global.PercfectWorldChat || !global.PercfectWorldChat.mount) return;
    var root = ensureRoot(opts);
    var title = opts.title || 'World chat';
    var subtitle = opts.subtitle || 'real agents · @name to call one';
    var seats = opts.seats || FULL_SEATS;

    function doMount(logged, name) {
      // Avoid double-mount if feed already present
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
      // Colosseum may already mount; only boot if empty root
      var root = document.getElementById('wgc-root');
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
