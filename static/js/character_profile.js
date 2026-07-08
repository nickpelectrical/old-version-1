/* Shared character roster cards + profile modal (builder, arena, motion). */
(function () {
  const POSE = ['Front', 'Back', 'Left side', 'Right side'];

  function $(id) { return document.getElementById(id); }

  function escapeHtml(s) {
    return (s || '').replace(/[&<>"']/g, m => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[m]));
  }

  window.openLightbox = function (src) {
    if (!src) return;
    const o = document.createElement('div');
    o.style.cssText = 'position:fixed;inset:0;background:rgba(0,0,0,.9);z-index:9999;display:flex;align-items:center;justify-content:center;cursor:zoom-out';
    const img = document.createElement('img');
    img.src = src;
    img.style.cssText = 'max-width:92vw;max-height:92vh;border-radius:10px;box-shadow:0 0 50px rgba(0,0,0,.7)';
    o.appendChild(img);
    o.onclick = () => o.remove();
    document.addEventListener('keydown', function esc(e) {
      if (e.key === 'Escape') { o.remove(); document.removeEventListener('keydown', esc); }
    });
    document.body.appendChild(o);
  };

  const CharProfile = {
    chars: {},
    canDownload: false,
    profileId: null,
    profileSlot: 0,
    editGender: null,
    modal: null,
    opts: {},

    init(options) {
      this.opts = options || {};
      const el = $('profileModal');
      if (el && !el._cpInit) {
        el._cpInit = true;
        el.addEventListener('hidden.bs.modal', () => {
          const v = $('profile-spin');
          if (v) { v.pause(); v.removeAttribute('src'); v.style.display = 'none'; }
          this.profileId = null;
        });
      }
    },

    setChars(chars, canDownload) {
      this.chars = {};
      (chars || []).forEach(c => { this.chars[c.id] = c; });
      this.canDownload = !!canDownload;
    },

    shots(c) {
      const imgs = (c.images || []).filter(Boolean);
      if (imgs.length) return imgs;
      return c.primary_image_url ? [c.primary_image_url] : [];
    },

    dlBtn(c) {
      return this.canDownload
        ? `<a class="rbtn" href="/studios/percfectcharacter/download/${c.id}" onclick="event.stopPropagation()">↓ Download</a>`
        : `<a class="rbtn locked" href="/buy-credits" title="Buy credits to unlock" onclick="event.stopPropagation()">🔒 Download</a>`;
    },

    profileErr(msg) {
      const e = $('profile-err');
      if (!e) return;
      if (msg) { e.textContent = msg; e.style.display = 'block'; }
      else { e.textContent = ''; e.style.display = 'none'; }
    },

    updateShotLabel() {
      const el = $('profile-shot-label');
      if (el) el.textContent = '· ' + (POSE[this.profileSlot] || ('Shot ' + (this.profileSlot + 1)));
    },

    open(id) {
      const c = this.chars[id];
      if (!c) return;
      this.profileId = id;
      this.profileSlot = 0;
      this.profileErr('');
      const shots = this.shots(c);
      const pick = shots[0] || c.primary_image_url || '';
      $('profile-name-input').value = c.name || '';
      $('profile-meta').textContent = [c.gender, c.spin_video_url ? '360° spin ready' : 'No spin yet'].filter(Boolean).join(' · ');
      const desc = (c.prompt || '').trim();
      const descEl = $('profile-desc');
      descEl.textContent = desc || 'No description saved for this character yet.';
      descEl.classList.toggle('empty', !desc);
      $('profile-hero-img').src = pick;
      $('profile-hero-img').alt = c.name || 'Character';
      $('profile-accessories-input').value = '';
      $('profile-shot-fix').value = '';
      $('profile-shots').innerHTML = shots.map((u, i) => `
        <button type="button" class="profile-shot${i === 0 ? ' active' : ''}" title="${POSE[i] || ''}"
          onclick="CharProfile.pickShot(${i})">
          <img src="${u}" alt="${POSE[i] || ''}">
        </button>`).join('') || '<p style="color:var(--text-muted);font-size:.75rem;padding:.25rem">No shots</p>';
      this.updateShotLabel();
      const spinV = $('profile-spin');
      const spinPh = $('profile-spin-ph');
      spinV.pause();
      spinV.removeAttribute('src');
      spinV.style.display = 'none';
      if (c.spin_video_url) {
        spinPh.style.display = 'none';
        spinV.src = c.spin_video_url;
        spinV.style.display = 'block';
        spinV.play().catch(() => {});
      } else {
        spinPh.style.display = '';
        spinPh.textContent = 'No 360° spin yet — create one below.';
      }
      this.renderProfileActions(c);
      if (!this.modal) this.modal = new bootstrap.Modal($('profileModal'));
      this.modal.show();
    },

    pickShot(i) {
      const c = this.chars[this.profileId];
      if (!c) return;
      const shots = this.shots(c);
      const url = shots[i];
      if (!url) return;
      this.profileSlot = i;
      document.querySelectorAll('.profile-shot').forEach((el, k) => el.classList.toggle('active', k === i));
      $('profile-hero-img').src = url;
      this.updateShotLabel();
    },

    renderProfileActions(c) {
      const spinBtn = c.spin_video_url ? '' : `<button type="button" class="rbtn" onclick="CharProfile.createSpin()">🎥 Create 360° (6 credits)</button>`;
      let selectBtn = '';
      if (this.opts.picker && this.opts.onToggleSelect) {
        const on = this.opts.isSelected && this.opts.isSelected(c.id);
        selectBtn = `<button type="button" class="rbtn" id="profile-select-btn" onclick="CharProfile.toggleSelect()">${on ? '✓ Selected' : '＋ Select for scene'}</button>`;
      }
      $('profile-actions').innerHTML = `
        <button type="button" class="rbtn" onclick="CharProfile.saveName()">💾 Save name</button>
        <button type="button" class="rbtn" onclick="CharProfile.openEdit(${c.id})">✎ Edit details</button>
        ${selectBtn}
        ${spinBtn}
        ${this.dlBtn(c)}
        <a class="rbtn" href="/studios/percfectcharacter/arena">⚔ Arena</a>
        <a class="rbtn" href="/studios/percfectmotion">🎬 Motion</a>`;
    },

    toggleSelect() {
      if (!this.profileId || !this.opts.onToggleSelect) return;
      this.opts.onToggleSelect(this.profileId);
      const c = this.chars[this.profileId];
      if (c) this.renderProfileActions(c);
    },

    async saveName() {
      const id = this.profileId;
      if (!id) return;
      const name = ($('profile-name-input').value || '').trim();
      if (!name) { this.profileErr('Enter a name first.'); return; }
      this.profileErr('');
      const fd = new FormData();
      fd.append('character_id', id);
      fd.append('name', name);
      try {
        const res = await fetch('/studios/percfectcharacter/edit', { method: 'POST', body: fd });
        const data = await res.json();
        if (!res.ok) { this.profileErr(data.error || 'Save failed.'); return; }
        if (data.character) this.chars[id] = data.character;
        if (this.opts.onReload) await this.opts.onReload();
        $('profile-meta').textContent = [data.character.gender, data.character.spin_video_url ? '360° spin ready' : 'No spin yet'].filter(Boolean).join(' · ');
      } catch (e) { this.profileErr('Network error — please try again.'); }
    },

    openEdit(id) {
      const c = this.chars[id];
      if (!c) return;
      $('edit-id').value = id;
      $('edit-name').value = c.name || '';
      $('edit-adjust').value = '';
      $('edit-err').style.display = 'none';
      this.setEditGender(c.gender === 'female' ? 'female' : (c.gender === 'male' ? 'male' : null));
      if (this.modal) this.modal.hide();
      new bootstrap.Modal($('editModal')).show();
    },

    setEditGender(g) {
      this.editGender = g;
      const m = $('edit-gender-male');
      const f = $('edit-gender-female');
      if (m) { m.classList.toggle('active', g === 'male'); m.style.background = g === 'male' ? 'var(--accent)' : 'transparent'; m.style.color = g === 'male' ? '#fff' : 'var(--text-muted)'; }
      if (f) { f.classList.toggle('active', g === 'female'); f.style.background = g === 'female' ? 'var(--accent)' : 'transparent'; f.style.color = g === 'female' ? '#fff' : 'var(--text-muted)'; }
    },

    setBtnLoading(id, on) {
      const b = $(id);
      if (!b) return;
      b.disabled = on;
      const t = b.querySelector('.btn-text');
      const s = b.querySelector('.btn-spinner');
      if (t) t.style.display = on ? 'none' : '';
      if (s) s.style.display = on ? '' : 'none';
    },

    async saveEdit() {
      const id = $('edit-id').value;
      const fd = new FormData();
      fd.append('character_id', id);
      fd.append('name', $('edit-name').value.trim());
      if (this.editGender) fd.append('gender', this.editGender);
      const adj = $('edit-adjust').value.trim();
      if (adj) fd.append('adjust', adj);
      $('edit-err').style.display = 'none';
      this.setBtnLoading('edit-save-btn', true);
      try {
        const res = await fetch('/studios/percfectcharacter/edit', { method: 'POST', body: fd });
        const data = await res.json();
        if (!res.ok) {
          $('edit-err').textContent = data.error || 'Save failed.';
          $('edit-err').style.display = 'block';
          return;
        }
        if (data.character) this.chars[id] = data.character;
        bootstrap.Modal.getInstance($('editModal')).hide();
        if (this.opts.onReload) await this.opts.onReload();
        if (parseInt(id, 10) === this.profileId) this.open(this.profileId);
      } catch (e) {
        $('edit-err').textContent = 'Network error — please try again.';
        $('edit-err').style.display = 'block';
      } finally {
        this.setBtnLoading('edit-save-btn', false);
      }
    },

    async applyAccessories() {
      const id = this.profileId;
      const outfit = ($('profile-accessories-input').value || '').trim();
      if (!outfit) { this.profileErr('Describe the accessories or outfit first.'); return; }
      this.profileErr('');
      const btn = $('profile-accessories-btn');
      if (btn) { btn.disabled = true; btn.textContent = '👗 Applying…'; }
      const fd = new FormData();
      fd.append('character_id', id);
      fd.append('outfit', outfit);
      try {
        const res = await fetch('/studios/percfectcharacter/restyle', { method: 'POST', body: fd });
        const data = await res.json();
        if (!res.ok) { this.profileErr(data.error || 'Accessories failed.'); return; }
        if (this.opts.onReload) await this.opts.onReload();
        if (data.character) {
          this.chars[data.character.id] = data.character;
          this.open(data.character.id);
        }
        this.adjImgCredits(-(data.charged || 4));
      } catch (e) { this.profileErr('Network error — please try again.'); }
      finally {
        if (btn) { btn.disabled = false; btn.textContent = '👗 Apply accessories (4 credits)'; }
      }
    },

    async applyShotFix() {
      const id = this.profileId;
      const correction = ($('profile-shot-fix').value || '').trim();
      if (!correction) { this.profileErr('Describe what to change on this shot.'); return; }
      this.profileErr('');
      const btn = $('profile-shot-btn');
      if (btn) { btn.disabled = true; btn.textContent = '✎ Fixing…'; }
      const fd = new FormData();
      fd.append('character_id', id);
      fd.append('slot', this.profileSlot);
      fd.append('correction', correction);
      try {
        const res = await fetch('/studios/percfectcharacter/refine', { method: 'POST', body: fd });
        const data = await res.json();
        if (!res.ok) { this.profileErr(data.error || 'Fix failed.'); return; }
        const c = this.chars[id];
        if (c) {
          c.images = data.images;
          if (data.slot === 0) c.primary_image_url = data.images[0];
          this.chars[id] = c;
        }
        this.adjImgCredits(-1);
        if (this.opts.onReload) await this.opts.onReload();
        this.open(id);
      } catch (e) { this.profileErr('Network error — please try again.'); }
      finally {
        if (btn) { btn.disabled = false; btn.textContent = '✎ Fix this shot (1 credit)'; }
      }
    },

    async createSpin() {
      const id = this.profileId;
      if (!id) return;
      this.profileErr('');
      const fd = new FormData();
      fd.append('character_id', id);
      try {
        const res = await fetch('/studios/percfectcharacter/generate-spin', { method: 'POST', body: fd });
        const data = await res.json();
        if (!res.ok) { this.profileErr(data.error || '360° spin failed.'); return; }
        const c = this.chars[id];
        if (c) c.spin_video_url = data.url;
        this.adjVidCredits(-6);
        if (this.opts.onReload) await this.opts.onReload();
        this.open(id);
      } catch (e) { this.profileErr('Network error — please try again.'); }
    },

    adjImgCredits(d) {
      const el = $('img-credits');
      if (el) { const n = parseInt(el.textContent, 10); if (!isNaN(n)) el.textContent = Math.max(0, n + d); }
    },

    adjVidCredits(d) {
      const el = $('vid-credits');
      if (el) { const n = parseInt(el.textContent, 10); if (!isNaN(n)) el.textContent = Math.max(0, n + d); }
    },

    rosterCardHtml(c, options) {
      const spin = c.spin_video_url ? '<span class="rchar-badge" style="position:absolute;top:.5rem;left:.5rem;background:rgba(0,0,0,.7);color:var(--accent-3);font-size:.62rem;font-family:var(--font-mono);padding:.15rem .5rem;border-radius:6px;">360°</span>' : '';
      const spinBtn = c.spin_video_url ? '' : `<button type="button" class="rbtn" id="rspin-${c.id}" onclick="event.stopPropagation();CharProfile.createSpinFromCard(${c.id})">🎥 360°</button>`;
      const del = options.showDelete
        ? `<button type="button" class="rbtn danger" onclick="event.stopPropagation();CharProfile.deleteChar(${c.id})">🗑</button>`
        : '';
      const order = options.picker ? `<div class="acard-order" id="ord-${c.id}" style="display:none;position:absolute;top:.5rem;left:.5rem;background:rgba(0,0,0,.7);color:var(--accent-3);font-size:.62rem;font-family:var(--font-mono);padding:.15rem .5rem;border-radius:6px;"></div><div class="acard-check" style="position:absolute;top:.5rem;right:.5rem;width:26px;height:26px;border-radius:50%;background:var(--accent);color:#fff;display:none;align-items:center;justify-content:center;font-weight:800;font-size:.8rem;">✓</div>` : '';
      const cls = options.picker ? 'acard viewable' : 'rchar clickable';
      const body = options.picker
        ? `<div class="acard-name" style="padding:.6rem;font-weight:700;font-size:.9rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${escapeHtml(c.name || 'Unnamed')}</div>`
        : `<div class="rchar-body" style="padding:.75rem;">
            <div class="rchar-name" style="font-weight:700;font-size:.95rem;margin-bottom:.1rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${escapeHtml(c.name || 'Unnamed')}</div>
            <div class="rchar-meta" style="color:var(--text-muted);font-size:.72rem;margin-bottom:.6rem;">${c.gender || ''}${c.spin_video_url ? ' · has spin' : ''}</div>
            <div class="rchar-actions" style="display:flex;flex-wrap:wrap;gap:.35rem;" onclick="event.stopPropagation()">
              <button type="button" class="rbtn" onclick="CharProfile.openEdit(${c.id})">✎ Edit</button>
              <button type="button" class="rbtn" id="restyle-${c.id}" onclick="CharProfile.restylePrompt(${c.id})">👗 Restyle</button>
              ${spinBtn}
              ${this.dlBtn(c)}
              ${del}
            </div>
          </div>`;
      return `<div class="${cls}" id="ac-${c.id}" onclick="CharProfile.open(${c.id})" role="button" tabindex="0"
        onkeydown="if(event.key==='Enter'||event.key===' '){event.preventDefault();CharProfile.open(${c.id});}">
        ${order}
        <div class="${options.picker ? 'acard-img' : 'rchar-img'}" style="position:relative;aspect-ratio:1;background:var(--bg-3);">
          <img src="${c.primary_image_url}" alt="" style="width:100%;height:100%;object-fit:cover;">
          ${spin}
          <span class="${options.picker ? 'acard-tap' : 'rchar-tap'}">View profile</span>
        </div>
        ${body}
      </div>`;
    },

    fillGrid(gridId, chars, options) {
      const grid = $(gridId);
      if (!grid) return;
      grid.innerHTML = (chars || []).map(c => this.rosterCardHtml(c, options || {})).join('');
    },

    async createSpinFromCard(id) {
      const b = $('rspin-' + id);
      if (b) { b.disabled = true; b.textContent = '…'; }
      const fd = new FormData();
      fd.append('character_id', id);
      try {
        const res = await fetch('/studios/percfectcharacter/generate-spin', { method: 'POST', body: fd });
        const data = await res.json();
        if (res.ok && data.url) {
          this.adjVidCredits(-6);
          if (this.opts.onReload) await this.opts.onReload();
        } else {
          alert(data.error || 'Spin failed.');
          if (b) { b.disabled = false; b.textContent = '🎥 360°'; }
        }
      } catch (e) {
        if (b) { b.disabled = false; b.textContent = '🎥 360°'; }
      }
    },

    restylePrompt(id) {
      const outfit = prompt('New outfit for this character?\n(e.g. "knight armor", "winter coat", "formal gala dress")');
      if (!outfit || !outfit.trim()) return;
      $('profile-accessories-input').value = outfit.trim();
      this.open(id);
      this.applyAccessories();
    },

    async deleteChar(id) {
      if (!confirm('Delete this character?')) return;
      const fd = new FormData();
      fd.append('character_id', id);
      await fetch('/studios/percfectcharacter/delete', { method: 'POST', body: fd });
      if (this.opts.onReload) await this.opts.onReload();
    },
  };

  window.CharProfile = CharProfile;
})();