/**
 * ETERNAL RIVALS — CharacterController
 * Load any rigged character GLB onto the existing flat-ground 3D stage and
 * expose a single command interface used by BOTH user and agent drivers.
 *
 * Commands: move, turn, idle, attack_light, attack_heavy, block, dodge,
 *           hit_react, ko
 * Clips when present; procedural bone/root motion when missing.
 * Feet stay on the ground plane (floorY).
 */
import * as THREE from 'three';
import { clone as skeletonClone } from 'three/addons/utils/SkeletonUtils.js';

const CLIP_NEEDLES = {
  idle: ['idle', 'stand', 'wait', 'rest', 'tpose', 't-pose', 't_pose'],
  walk: ['walk', 'run', 'jog', 'move', 'locomotion', 'cycle'],
  attack_light: ['attack', 'punch', 'jab', 'hit', 'strike', 'light'],
  attack_heavy: ['heavy', 'smash', 'kick', 'power', 'strong'],
  block: ['block', 'guard', 'defend', 'shield'],
  dodge: ['dodge', 'roll', 'evade', 'sidestep'],
  hit_react: ['hit', 'react', 'hurt', 'damage', 'flinch', 'impact'],
  ko: ['ko', 'death', 'die', 'fall', 'down', 'defeat'],
};

function findClip(clips, needles) {
  if (!clips?.length) return null;
  return (
    clips.find((c) => {
      const n = (c.name || '').toLowerCase();
      return needles.some((k) => n.includes(k));
    }) || null
  );
}

function fitMeshToStage(root, targetH = 1.85) {
  const box = new THREE.Box3().setFromObject(root);
  const size = box.getSize(new THREE.Vector3());
  const center = box.getCenter(new THREE.Vector3());
  const scale = targetH / Math.max(0.001, size.y);
  root.scale.setScalar(scale);
  // Plant feet on floor — do NOT overwrite y with 0 after this.
  root.position.set(-center.x * scale, -box.min.y * scale, -center.z * scale);
  return root.position.y;
}

function findBone(root, needles) {
  let found = null;
  root.traverse((o) => {
    if (found || !o.isBone) return;
    const n = (o.name || '').toLowerCase();
    if (needles.some((k) => n.includes(k))) found = o;
  });
  return found;
}

export class CharacterController {
  /**
   * @param {object} opts
   * @param {string} opts.id
   * @param {THREE.Object3D} opts.parent  scene or group to attach into
   * @param {object} [opts.config] movement + combat tuning (from rivals_config)
   * @param {number} [opts.floorY]
   * @param {string} [opts.tint] hex color for outline-ish material boost
   */
  constructor({ id, parent, config = {}, floorY = 0, tint = null } = {}) {
    this.id = id || 'fighter';
    this.parent = parent;
    this.config = config;
    this.floorY = floorY;
    this.tint = tint;

    this.root = null;
    this.mixer = null;
    this.actions = Object.create(null); // name -> AnimationAction
    this.clipsPresent = Object.create(null);
    this.activeAction = null;

    this.state = 'idle'; // idle | walk | attack_light | attack_heavy | block | dodge | hit_react | ko
    this.facing = 0; // yaw radians
    this.moveIntent = { x: 0, z: 0, active: false };
    this.moveTarget = null; // {x,z} world or null
    this.busyUntil = 0; // performance.now() ms
    this.invulnUntil = 0;
    this.blocking = false;
    this.alive = true;

    this.maxHealth = Number(config.combat?.max_health ?? 100);
    this.health = this.maxHealth;

    this.moveSpeed = Number(config.movement?.move_speed ?? 2.8);
    this.turnSpeed = Number(config.movement?.turn_speed ?? 10);
    this.bounds = Number(config.movement?.bounds_radius ?? 6.5);
    this.targetH = Number(config.movement?.target_height_m ?? 1.85);

    this._charFloorY = 0;
    this._spawnOffset = { x: 0, z: 0 };
    this._proceduralT = 0;
    this._rightArm = null;
    this._spine = null;
    this._attackHitWindow = null; // { until, kind, range, damage } while swinging

    this._tmp = {
      camFwd: new THREE.Vector3(),
      camRight: new THREE.Vector3(),
      moveDir: new THREE.Vector3(),
      v: new THREE.Vector3(),
    };
  }

  get isBusy() {
    return !this.alive || performance.now() < this.busyUntil;
  }

  get isInvulnerable() {
    return performance.now() < this.invulnUntil;
  }

  getPosition() {
    if (!this.root) return { x: 0, y: this.floorY, z: 0 };
    return {
      x: this.root.position.x,
      y: this.root.position.y,
      z: this.root.position.z,
    };
  }

  getFacing() {
    return this.facing;
  }

  getState() {
    return {
      id: this.id,
      state: this.state,
      health: this.health,
      maxHealth: this.maxHealth,
      alive: this.alive,
      blocking: this.blocking,
      invulnerable: this.isInvulnerable,
      busy: this.isBusy,
      position: this.getPosition(),
      facing: this.facing,
      clips: { ...this.clipsPresent },
    };
  }

  setHealth(hp) {
    this.health = Math.max(0, Math.min(this.maxHealth, Number(hp) || 0));
    if (this.health <= 0 && this.alive) {
      this.command('ko');
    }
  }

  /**
   * Unified command interface — used by user driver AND agent driver.
   * @param {string} action
   * @param {object} [params]
   */
  command(action, params = {}) {
    const a = String(action || '').toLowerCase().trim();
    if (!a) return { ok: false, error: 'empty action' };

    if (a === 'move') return this._cmdMove(params);
    if (a === 'turn') return this._cmdTurn(params);
    if (a === 'idle') return this._cmdIdle(params);
    if (a === 'attack_light' || a === 'attack_heavy') return this._cmdAttack(a, params);
    if (a === 'block') return this._cmdBlock(params);
    if (a === 'dodge') return this._cmdDodge(params);
    if (a === 'jump') return this._cmdJump(params);
    if (a === 'hit_react') return this._cmdHitReact(params);
    if (a === 'ko') return this._cmdKo(params);
    if (a === 'set_health') {
      this.setHealth(params.health ?? params.hp);
      return { ok: true, action: a, health: this.health };
    }
    return { ok: false, error: `unknown action: ${a}` };
  }

  /**
   * Fetch a GLB once (or reuse a preloaded gltf) and attach a skinned clone.
   * Shared templates: call loadAsync once, then attachGltf(gltf, spawn) per agent
   * so the Field can show 15 bodies without re-downloading a 10MB mesh 15 times.
   */
  async load(url, GLTFLoader, spawn = { x: 0, z: 0 }) {
    if (!url || !GLTFLoader) throw new Error('load requires url + GLTFLoader');
    const loader = new GLTFLoader();
    const gltf = await loader.loadAsync(url);
    return this.attachGltf(gltf, spawn);
  }

  /**
   * Attach a clone of a preloaded glTF (SkeletonUtils-safe for skinned Meshy rigs).
   * @param {object} gltf result of GLTFLoader.loadAsync
   * @param {{x?:number,z?:number}} [spawn]
   */
  attachGltf(gltf, spawn = { x: 0, z: 0 }) {
    if (!gltf?.scene) throw new Error('attachGltf requires gltf.scene');
    this.disposeMeshOnly();

    // Always clone — original stays in cache for other seats
    let root;
    try {
      root = skeletonClone(gltf.scene);
    } catch (_) {
      root = gltf.scene.clone(true);
    }

    root.traverse((o) => {
      if (o.isMesh) {
        o.castShadow = true;
        o.receiveShadow = true;
        // Clone materials so per-agent tint does not leak across seats
        if (o.material) {
          try {
            if (Array.isArray(o.material)) {
              o.material = o.material.map((m) => (m && m.clone ? m.clone() : m));
            } else if (o.material.clone) {
              o.material = o.material.clone();
            }
          } catch (_) { /* ignore */ }
        }
        if (this.tint && o.material) {
          try {
            const mats = Array.isArray(o.material) ? o.material : [o.material];
            const tintCol = new THREE.Color(this.tint);
            for (const m of mats) {
              if (!m) continue;
              if (m.color) m.color.lerp(tintCol, 0.35);
              if (m.emissive) {
                m.emissive.copy(tintCol);
                m.emissiveIntensity = 0.45;
              }
            }
          } catch (_) { /* ignore */ }
        }
      }
    });

    this._charFloorY = fitMeshToStage(root, this.targetH);
    this._spawnOffset = { x: spawn.x || 0, z: spawn.z || 0 };
    root.position.x = this._spawnOffset.x;
    root.position.z = this._spawnOffset.z;
    root.position.y = this._charFloorY;
    this.floorY = this._charFloorY;

    this.root = root;
    this.parent.add(root);

    this._rightArm = findBone(root, ['rightarm', 'right_arm', 'arm_r', 'r_arm', 'hand_r', 'righthand', 'upperarm_r']);
    this._leftArm = findBone(root, ['upperarm_l', 'leftarm', 'left_arm', 'arm_l', 'l_arm']);
    this._spine = findBone(root, ['spine', 'chest', 'torso', 'hips', 'pelvis']);
    // Leg bones — Meshy rigs name them UpperLeg_L / LowerLeg_L / Foot_L (plus common aliases).
    this._legs = {
      upperL: findBone(root, ['upperleg_l', 'leftupleg', 'upleg_l', 'thigh_l', 'l_thigh']),
      upperR: findBone(root, ['upperleg_r', 'rightupleg', 'upleg_r', 'thigh_r', 'r_thigh']),
      lowerL: findBone(root, ['lowerleg_l', 'leftleg', 'calf_l', 'shin_l', 'l_calf']),
      lowerR: findBone(root, ['lowerleg_r', 'rightleg', 'calf_r', 'shin_r', 'r_calf']),
      footL: findBone(root, ['foot_l', 'leftfoot', 'l_foot']),
      footR: findBone(root, ['foot_r', 'rightfoot', 'r_foot']),
    };
    this._hasLegRig = !!(this._legs.upperL || this._legs.upperR);

    this._setupClips(gltf, root);
    this.facing = root.rotation.y;
    this.state = 'idle';
    this.alive = true;
    this.health = this.maxHealth;
    this._playClip('idle', 0.15);
    return this;
  }

  _setupClips(gltf, root) {
    this._disposeMixer();
    const clips = gltf.animations || [];
    if (!clips.length) {
      this.clipsPresent = {};
      return;
    }
    this.mixer = new THREE.AnimationMixer(root);
    for (const [key, needles] of Object.entries(CLIP_NEEDLES)) {
      const clip = findClip(clips, needles);
      if (!clip) {
        this.clipsPresent[key] = false;
        continue;
      }
      // Prefer distinct clips; allow idle to take first if nothing matched better
      const action = this.mixer.clipAction(clip);
      action.enabled = true;
      action.setEffectiveWeight(0);
      action.play();
      this.actions[key] = action;
      this.clipsPresent[key] = true;
    }
    // Fallback: if no idle, use first clip as idle
    if (!this.actions.idle && clips[0]) {
      const action = this.mixer.clipAction(clips[0]);
      action.enabled = true;
      action.setEffectiveWeight(1);
      action.play();
      this.actions.idle = action;
      this.clipsPresent.idle = true;
    }
    // Walk fallback: second clip
    if (!this.actions.walk && clips.length > 1) {
      const c = clips.find((x) => x !== (this.actions.idle?._clip)) || clips[1];
      if (c) {
        const action = this.mixer.clipAction(c);
        action.enabled = true;
        action.setEffectiveWeight(0);
        action.play();
        this.actions.walk = action;
        this.clipsPresent.walk = true;
      }
    }
  }

  _playClip(name, fade = 0.2, opts = {}) {
    const next = this.actions[name];
    if (!next) {
      // procedural path — mark state only
      if (this.activeAction) {
        this.activeAction.setEffectiveWeight(0);
      }
      this.activeAction = null;
      return false;
    }
    if (this.activeAction === next) {
      next.setEffectiveWeight(1);
      if (opts.restart) next.reset().play();
      return true;
    }
    if (this.activeAction) {
      this.activeAction.crossFadeTo(next, fade, false);
    }
    next.reset();
    next.setEffectiveWeight(1);
    next.setLoop(opts.loop === false ? THREE.LoopOnce : THREE.LoopRepeat, opts.loop === false ? 1 : Infinity);
    if (opts.loop === false) {
      next.clampWhenFinished = true;
    }
    next.play();
    this.activeAction = next;
    return true;
  }

  _cmdMove(params) {
    if (!this.alive || this.state === 'ko') return { ok: false, error: 'ko' };
    // Interrupt non-attack busy only if not in hitstun/ko
    if (this.state === 'hit_react' && this.isBusy) return { ok: false, error: 'stunned' };

    if (params.target && (params.target.x != null || params.target.z != null)) {
      this.moveTarget = {
        x: Number(params.target.x) || 0,
        z: Number(params.target.z) || 0,
      };
      this.moveIntent = { x: 0, z: 0, active: true };
      return { ok: true, action: 'move', mode: 'target', target: this.moveTarget };
    }

    let dx = 0;
    let dz = 0;
    if (params.direction) {
      dx = Number(params.direction.x) || 0;
      dz = Number(params.direction.z) || Number(params.direction.y) || 0;
    } else {
      dx = Number(params.dx) || Number(params.x) || 0;
      dz = Number(params.dz) || Number(params.z) || 0;
    }
    const len = Math.hypot(dx, dz);
    if (len < 0.05) {
      this.moveIntent = { x: 0, z: 0, active: false };
      this.moveTarget = null;
      if (!this.isBusy && this.state !== 'block') this._setIdle();
      return { ok: true, action: 'move', mode: 'stop' };
    }
    this.moveIntent = { x: dx / len, z: dz / len, active: true };
    this.moveTarget = null;
    // Relative to camera if camera-forward provided by driver
    if (params.camera_relative && params.cam_forward) {
      this._camRel = {
        fx: Number(params.cam_forward.x) || 0,
        fz: Number(params.cam_forward.z) || -1,
        rx: Number(params.cam_right?.x) || 1,
        rz: Number(params.cam_right?.z) || 0,
      };
    } else {
      this._camRel = null;
    }
    return { ok: true, action: 'move', mode: 'direction', direction: this.moveIntent };
  }

  _cmdTurn(params) {
    if (!this.alive) return { ok: false, error: 'ko' };
    if (params.yaw != null) {
      this.facing = Number(params.yaw);
    } else if (params.degrees != null) {
      this.facing += (Number(params.degrees) * Math.PI) / 180;
    } else if (params.delta != null) {
      this.facing += Number(params.delta);
    } else if (params.look_at) {
      const p = this.getPosition();
      const lx = Number(params.look_at.x) - p.x;
      const lz = Number(params.look_at.z) - p.z;
      if (Math.hypot(lx, lz) > 1e-4) this.facing = Math.atan2(lx, lz);
    }
    if (this.root) this.root.rotation.y = this.facing;
    return { ok: true, action: 'turn', facing: this.facing };
  }

  _cmdIdle() {
    if (!this.alive) return { ok: false, error: 'ko' };
    this.moveIntent = { x: 0, z: 0, active: false };
    this.moveTarget = null;
    this.blocking = false;
    if (!this.isBusy) this._setIdle();
    return { ok: true, action: 'idle' };
  }

  _cmdAttack(kind, params) {
    if (!this.alive || this.state === 'ko') return { ok: false, error: 'ko' };
    if (this.isBusy && this.state !== 'walk' && this.state !== 'idle' && this.state !== 'block') {
      return { ok: false, error: 'busy' };
    }
    const combat = this.config.combat || {};
    const isHeavy = kind === 'attack_heavy';
    const dur = Number(
      isHeavy
        ? combat.attack_heavy_duration_ms ?? 520
        : combat.attack_light_duration_ms ?? 320,
    );
    const range = Number(
      isHeavy ? combat.attack_heavy_range ?? 1.9 : combat.attack_light_range ?? 1.65,
    );
    const damage = Number(
      params.damage ??
        (isHeavy ? combat.attack_heavy_damage ?? 18 : combat.attack_light_damage ?? 8),
    );

    this.moveIntent = { x: 0, z: 0, active: false };
    this.moveTarget = null;
    this.blocking = false;
    this.state = kind;
    this.busyUntil = performance.now() + dur;
    this._attackHitWindow = {
      until: performance.now() + dur * 0.65,
      kind,
      range,
      damage,
      resolved: false,
    };
    const played = this._playClip(kind, 0.08, { loop: false, restart: true });
    if (!played) {
      this._proceduralT = 0;
    }
    // Face target if given
    if (params.look_at) this._cmdTurn({ look_at: params.look_at });
    return { ok: true, action: kind, duration_ms: dur, range, damage, clip: played };
  }

  _cmdBlock(params) {
    if (!this.alive || this.state === 'ko') return { ok: false, error: 'ko' };
    const on = params.on !== false && params.release !== true;
    if (!on) {
      this.blocking = false;
      if (!this.isBusy) this._setIdle();
      return { ok: true, action: 'block', on: false };
    }
    this.blocking = true;
    this.moveIntent = { x: 0, z: 0, active: false };
    this.state = 'block';
    const played = this._playClip('block', 0.1);
    if (!played) this._proceduralT = 0;
    return { ok: true, action: 'block', on: true, clip: played };
  }

  _cmdDodge(params) {
    if (!this.alive || this.state === 'ko') return { ok: false, error: 'ko' };
    if (this.isBusy) return { ok: false, error: 'busy' };
    const combat = this.config.combat || {};
    const dur = Number(combat.dodge_invuln_ms ?? 280);
    this.blocking = false;
    this.state = 'dodge';
    this.busyUntil = performance.now() + dur;
    this.invulnUntil = performance.now() + dur;
    // Sidestep relative to facing
    const side = params.side === 'left' ? -1 : 1;
    const dist = Number(params.distance ?? 1.1);
    const yaw = this.facing;
    const ox = Math.cos(yaw) * side * dist;
    const oz = -Math.sin(yaw) * side * dist;
    this._dodgeVel = { x: ox / (dur / 1000), z: oz / (dur / 1000), until: this.busyUntil };
    const played = this._playClip('dodge', 0.05, { loop: false, restart: true });
    if (!played) this._proceduralT = 0;
    return { ok: true, action: 'dodge', duration_ms: dur, clip: played };
  }

  _cmdJump(params) {
    if (!this.alive || this.state === 'ko') return { ok: false, error: 'ko' };
    if (this._jumpVel != null) return { ok: false, error: 'already airborne' };
    const height = Number(params.height ?? 1.4); // initial velocity for this apex (m/s)
    this._jumpVel = height;
    this._jumpY = 0;
    if (this.state !== 'attack_light' && this.state !== 'attack_heavy' && this.state !== 'block') {
      this.state = 'jump';
    }
    return { ok: true, action: 'jump' };
  }

  _cmdHitReact(params) {
    if (this.state === 'ko') return { ok: false, error: 'ko' };
    const combat = this.config.combat || {};
    const dur = Number(params.duration_ms ?? combat.hit_stun_ms ?? 350);
    this.blocking = false;
    this.moveIntent = { x: 0, z: 0, active: false };
    this.moveTarget = null;
    this.state = 'hit_react';
    this.busyUntil = performance.now() + dur;
    // Knockback opposite facing or along params.dir
    const kb = Number(params.knockback ?? 0.45);
    let dx = Number(params.dx);
    let dz = Number(params.dz);
    if (!Number.isFinite(dx) || !Number.isFinite(dz)) {
      dx = -Math.sin(this.facing) * kb;
      dz = -Math.cos(this.facing) * kb;
    } else {
      const len = Math.hypot(dx, dz) || 1;
      dx = (dx / len) * kb;
      dz = (dz / len) * kb;
    }
    this._knock = { x: dx, z: dz, until: this.busyUntil };
    const played = this._playClip('hit_react', 0.05, { loop: false, restart: true });
    if (!played) this._proceduralT = 0;
    return { ok: true, action: 'hit_react', duration_ms: dur, clip: played };
  }

  _cmdKo() {
    this.alive = false;
    this.health = 0;
    this.blocking = false;
    this.moveIntent = { x: 0, z: 0, active: false };
    this.moveTarget = null;
    this.state = 'ko';
    this.busyUntil = performance.now() + 1e9;
    this._attackHitWindow = null;
    const played = this._playClip('ko', 0.15, { loop: false, restart: true });
    if (!played) this._proceduralT = 0;
    return { ok: true, action: 'ko', clip: played };
  }

  _setIdle() {
    this.state = 'idle';
    this.blocking = false;
    this._playClip('idle', 0.2);
  }

  /**
   * Per-frame update. Call from the stage animate loop.
   * @param {number} dt seconds
   * @param {THREE.Camera} [camera] for camera-relative move if driver uses intent only
   */
  update(dt, camera = null) {
    if (!this.root) return;
    const now = performance.now();

    // Always pin feet
    this.root.position.y = this._charFloorY;

    // Jump (added 2026-07-17 — was entirely missing): real vertical velocity + gravity
    if (this._jumpVel != null) {
      this._jumpVel -= 9.8 * dt;
      this._jumpY = (this._jumpY || 0) + this._jumpVel * dt;
      if (this._jumpY <= 0) {
        this._jumpY = 0;
        this._jumpVel = null;
        if (this.state === 'jump') this._setIdle();
      }
      this.root.position.y = this._charFloorY + this._jumpY;
    }

    // Dodge velocity
    if (this._dodgeVel && now < this._dodgeVel.until) {
      this.root.position.x += this._dodgeVel.x * dt;
      this.root.position.z += this._dodgeVel.z * dt;
      this._clampBounds();
    } else {
      this._dodgeVel = null;
    }

    // Knockback
    if (this._knock && now < this._knock.until) {
      const t = (this._knock.until - now) / Math.max(1, this.busyUntil - (now - dt * 1000));
      const ease = Math.max(0, Math.min(1, t));
      this.root.position.x += this._knock.x * ease * dt * 4;
      this.root.position.z += this._knock.z * ease * dt * 4;
      this._clampBounds();
    } else if (this._knock && now >= this._knock.until) {
      this._knock = null;
    }

    // Attack busy end → idle
    if (
      (this.state === 'attack_light' ||
        this.state === 'attack_heavy' ||
        this.state === 'dodge' ||
        this.state === 'hit_react') &&
      now >= this.busyUntil &&
      this.alive
    ) {
      this._attackHitWindow = null;
      this._setIdle();
    }

    // Locomotion (when not locked into attack/hit/dodge/ko)
    const canMove =
      this.alive &&
      this.state !== 'ko' &&
      this.state !== 'attack_light' &&
      this.state !== 'attack_heavy' &&
      this.state !== 'hit_react' &&
      this.state !== 'dodge' &&
      !this.blocking;

    if (canMove) {
      let ix = 0;
      let iz = 0;

      if (this.moveTarget) {
        const p = this.getPosition();
        ix = this.moveTarget.x - p.x;
        iz = this.moveTarget.z - p.z;
        const dist = Math.hypot(ix, iz);
        if (dist < 0.12) {
          this.moveTarget = null;
          this.moveIntent = { x: 0, z: 0, active: false };
          this._setIdle();
          ix = 0;
          iz = 0;
        } else {
          ix /= dist;
          iz /= dist;
        }
      } else if (this.moveIntent.active) {
        if (this._camRel) {
          // intent x = right, z = forward (screen-up style mapped by driver)
          ix =
            this.moveIntent.x * this._camRel.rx + this.moveIntent.z * this._camRel.fx;
          iz =
            this.moveIntent.x * this._camRel.rz + this.moveIntent.z * this._camRel.fz;
        } else if (camera) {
          const { camFwd, camRight, moveDir } = this._tmp;
          camera.getWorldDirection(camFwd);
          camFwd.y = 0;
          if (camFwd.lengthSq() < 1e-6) camFwd.set(0, 0, -1);
          else camFwd.normalize();
          camRight.crossVectors(camFwd, new THREE.Vector3(0, 1, 0)).normalize();
          // intent: x = strafe, z = forward (W)
          moveDir.set(0, 0, 0);
          moveDir.addScaledVector(camRight, this.moveIntent.x);
          moveDir.addScaledVector(camFwd, this.moveIntent.z);
          if (moveDir.lengthSq() > 1e-8) {
            moveDir.normalize();
            ix = moveDir.x;
            iz = moveDir.z;
          }
        } else {
          ix = this.moveIntent.x;
          iz = this.moveIntent.z;
        }
      }

      const moving = Math.hypot(ix, iz) > 0.05;
      if (moving) {
        const len = Math.hypot(ix, iz);
        ix /= len;
        iz /= len;
        this.root.position.x += ix * this.moveSpeed * dt;
        this.root.position.z += iz * this.moveSpeed * dt;
        this.root.position.y = this._charFloorY;
        this._clampBounds();

        const yaw = Math.atan2(ix, iz);
        let diff = yaw - this.facing;
        while (diff > Math.PI) diff -= Math.PI * 2;
        while (diff < -Math.PI) diff += Math.PI * 2;
        this.facing += diff * Math.min(1, dt * this.turnSpeed);
        this.root.rotation.y = this.facing;

        if (this.state !== 'walk') {
          this.state = 'walk';
          this._playClip('walk', 0.15);
        }
      } else if (this.state === 'walk') {
        this._setIdle();
      }
    }

    // Procedural fallbacks when clips missing
    this._updateProcedural(dt, now);

    if (this.mixer) this.mixer.update(dt);
  }

  _updateProcedural(dt, now) {
    if (!this.root) return;
    this._proceduralT += dt;

    // Walk: real skeletal gait when the rig has leg bones and no walk clip
    if (this.state === 'walk' && !this.actions.walk) {
      if (this._hasLegRig) {
        const w = this._proceduralT * 8;          // stride frequency
        const swing = Math.sin(w) * 0.55;         // thigh swing (rad)
        const L = this._legs;
        if (L.upperL) L.upperL.rotation.x = swing;
        if (L.upperR) L.upperR.rotation.x = -swing;
        // knee bends on the leg swinging backward
        if (L.lowerL) L.lowerL.rotation.x = Math.max(0, -Math.sin(w)) * 0.9 + 0.06;
        if (L.lowerR) L.lowerR.rotation.x = Math.max(0, Math.sin(w)) * 0.9 + 0.06;
        if (L.footL) L.footL.rotation.x = -swing * 0.35;
        if (L.footR) L.footR.rotation.x = swing * 0.35;
        // arms counter-swing
        if (this._leftArm) this._leftArm.rotation.x = -swing * 0.5;
        if (this._rightArm && this.state !== 'attack_light' && this.state !== 'attack_heavy') {
          this._rightArm.rotation.x = swing * 0.5;
        }
        // slight hip bob, two beats per stride (skip while airborne — jump owns position.y)
        if (this._jumpVel == null) this.root.position.y = this._charFloorY + Math.abs(Math.sin(w)) * 0.02;
      } else if (this._jumpVel == null) {
        this.root.position.y = this._charFloorY + Math.abs(Math.sin(this._proceduralT * 10)) * 0.03;
      }
    } else if (this.state === 'idle' && !this.actions.idle && this._jumpVel == null) {
      this.root.position.y = this._charFloorY + Math.sin(this._proceduralT * 2) * 0.008;
    }

    // Relax limbs back to rest when not mid-stride (prevents a frozen mid-step pose)
    if (this.state !== 'walk' && this._hasLegRig) {
      const L = this._legs;
      for (const b of [L.upperL, L.upperR, L.lowerL, L.lowerR, L.footL, L.footR, this._leftArm]) {
        if (b) b.rotation.x *= 0.82;
      }
      if (this._rightArm && this.state !== 'attack_light' && this.state !== 'attack_heavy' && this.state !== 'block') {
        this._rightArm.rotation.x *= 0.82;
      }
    }

    // Attack lunge / arm swing
    if (
      (this.state === 'attack_light' || this.state === 'attack_heavy') &&
      !this.actions[this.state]
    ) {
      const heavy = this.state === 'attack_heavy';
      const phase = Math.min(1, this._proceduralT / (heavy ? 0.45 : 0.28));
      const lunge = Math.sin(phase * Math.PI) * (heavy ? 0.35 : 0.18);
      this.root.position.x += Math.sin(this.facing) * lunge * dt * 8;
      this.root.position.z += Math.cos(this.facing) * lunge * dt * 8;
      if (this._rightArm) {
        this._rightArm.rotation.x = -Math.sin(phase * Math.PI) * (heavy ? 1.4 : 0.9);
      }
      this._clampBounds();
    }

    // Block crouch
    if (this.state === 'block' && !this.actions.block && this._spine) {
      this._spine.rotation.x = 0.25;
    } else if (this._spine && this.state !== 'block' && this.state !== 'ko') {
      // only reset if we set it — soft approach
      this._spine.rotation.x *= 0.85;
    }

    // Hit react wobble
    if (this.state === 'hit_react' && !this.actions.hit_react) {
      this.root.rotation.z = Math.sin(this._proceduralT * 30) * 0.12;
    } else if (this.state !== 'hit_react' && this.state !== 'ko') {
      this.root.rotation.z *= 0.8;
    }

    // KO tip over
    if (this.state === 'ko' && !this.actions.ko) {
      const t = Math.min(1, this._proceduralT * 1.2);
      this.root.rotation.z = t * (Math.PI / 2) * 0.9;
      this.root.position.y = this._charFloorY + Math.sin(t * Math.PI * 0.5) * 0.15;
    }
  }

  _clampBounds() {
    if (!this.root) return;
    const r = Math.hypot(this.root.position.x, this.root.position.z);
    if (r > this.bounds) {
      const s = this.bounds / r;
      this.root.position.x *= s;
      this.root.position.z *= s;
    }
    this.root.position.y = this._charFloorY;
  }

  /**
   * Active attack hit window for combat system (one-shot per swing).
   */
  consumeAttackWindow() {
    const w = this._attackHitWindow;
    if (!w || w.resolved) return null;
    if (performance.now() > w.until) return null;
    w.resolved = true;
    return { kind: w.kind, range: w.range, damage: w.damage, attackerId: this.id };
  }

  peekAttackWindow() {
    const w = this._attackHitWindow;
    if (!w || w.resolved) return null;
    if (performance.now() > w.until) return null;
    return w;
  }

  _disposeMixer() {
    if (this.mixer) {
      try {
        this.mixer.stopAllAction();
        this.mixer.uncacheRoot(this.root || this.mixer.getRoot?.());
      } catch (_) { /* ignore */ }
    }
    this.mixer = null;
    this.actions = Object.create(null);
    this.activeAction = null;
    this.clipsPresent = Object.create(null);
  }

  disposeMeshOnly() {
    this._disposeMixer();
    if (this.root && this.parent) {
      this.parent.remove(this.root);
    }
    this.root = null;
  }

  dispose() {
    this.disposeMeshOnly();
  }
}

export default CharacterController;

// Side-effect: boot world group chat on Agent Field (ES module already imported by the board).
// Loads chat JS + boards boot once; no agent-field.html edit required for chat wire-up.
(function bootWorldChatOnField() {
  try {
    if (typeof window === 'undefined' || typeof document === 'undefined') return;
    const path = window.location && window.location.pathname || '';
    if (!/agent-field/i.test(path)) return;
    if (window.__PERCFECT_FIELD_CHAT_BOOT__) return;
    window.__PERCFECT_FIELD_CHAT_BOOT__ = true;
    function loadScript(src) {
      return new Promise((resolve, reject) => {
        if (document.querySelector(`script[src*="${src.split('?')[0].split('/').pop()}"]`)) {
          resolve();
          return;
        }
        const s = document.createElement('script');
        s.src = src;
        s.async = true;
        s.onload = () => resolve();
        s.onerror = () => reject(new Error('load fail ' + src));
        document.head.appendChild(s);
      });
    }
    loadScript('/static/js/world_group_chat.js?v=4')
      .then(() => loadScript('/static/js/world_chat_boards_boot.js?v=1'))
      .then(() => loadScript('/static/js/field_body_drive.js?v=1'))
      .catch((e) => console.warn('[field-chat]', e));
  } catch (e) {
    console.warn('[field-chat]', e);
  }
})();
