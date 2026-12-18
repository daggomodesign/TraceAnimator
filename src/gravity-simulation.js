/* TraceAnimator gravity prototype; standalone, deterministic and DOM-free. */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (root) root.TraceAnimatorGravity = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const VERSION = '0.2.0-axis-integration';
  const POSE_KEYS = Object.freeze(['x', 'y', 'rotation', 'scale', 'opacity']);
  const DEFAULT_POSE = Object.freeze({ x: 0, y: 0, rotation: 0, scale: 100, opacity: 100 });
  const LIMITS = Object.freeze({
    duration: [0.1, 60], fps: [1, 60], gravity: [0, 5000],
    groundY: [-10000, 10000], radius: [0, 1000],
    initialVelocityY: [-20000, 20000], mass: [1e-6, 1000], restitution: [0, 1],
    maxAbsPosition: 100000, integrationStep: 1 / 120, maxOutputFrames: 3601
  });
  const MATERIALS = Object.freeze({
    rubber: Object.freeze({ restitution: 0.82, squash: 0.65 }),
    wood: Object.freeze({ restitution: 0.35, squash: 0.38 }),
    metal: Object.freeze({ restitution: 0.18, squash: 0.22 }),
    custom: Object.freeze({ restitution: 0.5, squash: 0.45 })
  });

  function finite(name, value, min, max) {
    if (!Number.isFinite(value) || value < min || value > max) {
      throw new RangeError(name + ' must be finite and between ' + min + ' and ' + max + '.');
    }
    return value;
  }
  function clonePose(pose) {
    const out = {};
    for (const key of POSE_KEYS) {
      const value = pose && pose[key];
      if (!Number.isFinite(value)) throw new TypeError('Pose is missing a finite ' + key + '.');
      out[key] = value;
    }
    for (const key of ['scaleX', 'scaleY']) {
      if (pose && pose[key] !== undefined) {
        if (!Number.isFinite(pose[key])) throw new TypeError('Pose has a non-finite ' + key + '.');
        out[key] = pose[key];
      }
    }
    if (pose && typeof pose.easing === 'string') out.easing = pose.easing;
    return out;
  }
  function validateFrames(frames) {
    if (!Array.isArray(frames) || frames.length < 1) throw new TypeError('track.frames must be a non-empty array.');
    let previous = -Infinity;
    const copy = frames.map((frame) => {
      if (!frame || !Number.isFinite(frame.t) || frame.t < 0 || frame.t <= previous) {
        throw new TypeError('track.frames must have strictly increasing non-negative times.');
      }
      previous = frame.t;
      return Object.assign({ t: frame.t }, clonePose(frame));
    });
    return copy;
  }
  function linearPose(frames, t) {
    if (t <= frames[0].t) return clonePose(frames[0]);
    if (t >= frames[frames.length - 1].t) return clonePose(frames[frames.length - 1]);
    let i = 1;
    while (frames[i].t < t) i++;
    const a = frames[i - 1], b = frames[i], p = (t - a.t) / (b.t - a.t);
    const pose = {};
    for (const key of POSE_KEYS) pose[key] = a[key] + (b[key] - a[key]) * p;
    for (const key of ['scaleX', 'scaleY']) pose[key] = (a[key] === undefined ? 100 : a[key]) + ((b[key] === undefined ? 100 : b[key]) - (a[key] === undefined ? 100 : a[key])) * p;
    return pose;
  }
  function resolvePose(frames, t, sampler) {
    return clonePose(typeof sampler === 'function' ? sampler(t, frames) : linearPose(frames, t));
  }

  /** Simulate one vertically falling object against a static horizontal floor.
   * Coordinates use SVG convention (positive Y points down); radius is the
   * object's vertical collision radius in SVG units. Other objects are ignored.
   */
  function simulate(options) {
    const o = options || {};
    const frames = validateFrames(o.frames);
    const duration = finite('duration', o.duration, ...LIMITS.duration);
    const fps = finite('fps', o.fps === undefined ? 24 : o.fps, ...LIMITS.fps);
    const gravity = finite('gravity', o.gravity === undefined ? 980 : o.gravity, ...LIMITS.gravity);
    const groundY = finite('groundY', o.groundY, ...LIMITS.groundY);
    const radius = finite('radius', o.radius === undefined ? 0 : o.radius, ...LIMITS.radius);
    const initialVelocityY = finite('initialVelocityY', o.initialVelocityY === undefined ? 0 : o.initialVelocityY, ...LIMITS.initialVelocityY);
    const mass = finite('mass', o.mass === undefined ? 1 : o.mass, ...LIMITS.mass);
    const material = o.material || 'rubber';
    if (!Object.prototype.hasOwnProperty.call(MATERIALS, material)) throw new TypeError('Unknown material preset: ' + material);
    const restitution = finite('restitution', o.restitution === undefined ? MATERIALS[material].restitution : o.restitution, ...LIMITS.restitution);
    const samplePose = o.samplePose;
    if (samplePose !== undefined && typeof samplePose !== 'function') throw new TypeError('samplePose must be a function.');
    const basePose = resolvePose(frames, 0, samplePose);
    let y = basePose.y;
    let velocityY = initialVelocityY;
    let lastImpactVelocity = 0;
    let impactPulse = 0;
    let grounded = false;
    const floorCenterY = groundY - radius;
    if (y >= floorCenterY) { y = floorCenterY; if (velocityY > 0) velocityY = 0; grounded = true; }
    const interval = 1 / fps;
    const count = Math.floor(duration / interval);
    const times = [];
    for (let i = 0; i <= count; i++) times.push(Math.min(duration, i * interval));
    if (times[times.length - 1] < duration - 1e-10) times.push(duration);
    if (times.length > LIMITS.maxOutputFrames) throw new RangeError('Output frame limit exceeded.');

    const output = [];
    let clock = 0;
    for (const targetTime of times) {
      while (clock < targetTime - 1e-12) {
        const dt = Math.min(LIMITS.integrationStep, targetTime - clock);
        if (!grounded) {
          velocityY = Math.max(-20000, Math.min(20000, velocityY + gravity * dt));
          y += velocityY * dt;
          if (y >= floorCenterY) {
            y = floorCenterY;
            lastImpactVelocity = Math.max(0, velocityY);
            impactPulse = lastImpactVelocity;
            velocityY = -velocityY * restitution;
            grounded = false;
            if (Math.abs(velocityY) < 20) { velocityY = 0; grounded = true; }
          }
        } else if (gravity > 0) {
          // Release a resting body into the integrator; the contact constraint
          // immediately cancels its tiny first-step bounce when below threshold.
          grounded = false;
          velocityY = 0;
        }
        impactPulse *= Math.exp(-dt / 0.12);
        if (!Number.isFinite(y) || Math.abs(y) > LIMITS.maxAbsPosition) throw new RangeError('Simulation exceeded the safe position limit.');
        clock += dt;
      }
      const pose = resolvePose(frames, targetTime, samplePose);
      // The physical trajectory owns vertical position; all other original pose
      // channels remain sampled from the animator's existing track.
      pose.y = y;
      const impactEnergy = 0.5 * mass * impactPulse * impactPulse;
      const squash = Math.min(35, Math.sqrt(impactEnergy) * MATERIALS[material].squash);
      output.push({
        t: targetTime, x: pose.x, y: pose.y, rotation: pose.rotation,
        scale: pose.scale, scaleX: (pose.scaleX === undefined ? 100 : pose.scaleX) * (1 + squash / 100),
        scaleY: (pose.scaleY === undefined ? 100 : pose.scaleY) * (1 - squash * 0.7 / 100), opacity: pose.opacity, velocityY,
        grounded, impactVelocity: impactPulse, impactEnergy, squash
      });
    }
    return Object.freeze({
      version: VERSION, duration, fps, gravity, groundY, radius, mass, material, restitution,
      supportsSquashStretch: true,
      frames: Object.freeze(output.map((frame) => Object.freeze(frame))),
      sourceFrames: Object.freeze(frames.map((frame) => Object.freeze(Object.assign({}, frame))))
    });
  }

  function sameFrames(a, b) {
    if (!Array.isArray(a) || !Array.isArray(b) || a.length !== b.length) return false;
    for (let i = 0; i < a.length; i++) {
      const ka = Object.keys(a[i]).sort(), kb = Object.keys(b[i]).sort();
      if (ka.length !== kb.length || ka.some((k, j) => k !== kb[j] || a[i][k] !== b[i][k])) return false;
    }
    return true;
  }

  /** Construct a guarded, reversible bake for a TraceAnimator-style track.
   * Existing X/rotation/scale/opacity are sampled and retained; physics owns Y.
   * A caller may pass samplePose(t) using the editor's `at(track, t)` so the
   * current easing rules are honored. No mutation occurs until apply().
   */
  function createBakePlan(track, simulation, options) {
    if (!track || !Array.isArray(track.frames)) throw new TypeError('A track with frames is required.');
    if (!simulation || !Array.isArray(simulation.frames) || !simulation.frames.length) throw new TypeError('A simulation result is required.');
    const opts = options || {};
    const before = validateFrames(track.frames);
    const sampler = opts.samplePose;
    if (sampler !== undefined && typeof sampler !== 'function') throw new TypeError('samplePose must be a function.');
    const baseY = resolvePose(before, 0, sampler).y;
    const centerOffset = opts.centerOffset === undefined ? 0 : finite('centerOffset', opts.centerOffset, -LIMITS.maxAbsPosition, LIMITS.maxAbsPosition);
    const bakeFrames = simulation.frames.slice();
    for (const source of before) {
      if (!bakeFrames.some((frame) => Math.abs(frame.t - source.t) < 1e-9)) {
        let lo = simulation.frames[0], hi = simulation.frames[simulation.frames.length - 1];
        for (let i = 1; i < simulation.frames.length; i++) { if (simulation.frames[i].t >= source.t) { lo = simulation.frames[i - 1]; hi = simulation.frames[i]; break; } }
        const p = hi.t === lo.t ? 0 : (source.t - lo.t) / (hi.t - lo.t);
        const loPose = resolvePose(before, lo.t, sampler), hiPose = resolvePose(before, hi.t, sampler), sourcePose = resolvePose(before, source.t, sampler);
        const loX = loPose.scaleX === undefined ? 100 : loPose.scaleX, hiX = hiPose.scaleX === undefined ? 100 : hiPose.scaleX;
        const loY = loPose.scaleY === undefined ? 100 : loPose.scaleY, hiY = hiPose.scaleY === undefined ? 100 : hiPose.scaleY;
        const ratioX = (lo.scaleX / loX) + (hi.scaleX / hiX - lo.scaleX / loX) * p;
        const ratioY = (lo.scaleY / loY) + (hi.scaleY / hiY - lo.scaleY / loY) * p;
        bakeFrames.push(Object.assign({}, lo, { t: source.t, y: lo.y + (hi.y - lo.y) * p,
          scaleX: (sourcePose.scaleX === undefined ? 100 : sourcePose.scaleX) * ratioX,
          scaleY: (sourcePose.scaleY === undefined ? 100 : sourcePose.scaleY) * ratioY }));
      }
    }
    bakeFrames.sort((a, b) => a.t - b.t);
    const after = bakeFrames.map((frame) => {
      const pose = resolvePose(before, frame.t, sampler);
      const original = before.find((f) => Math.abs(f.t - frame.t) < 1e-9);
      return { t: frame.t, x: pose.x, y: frame.y - centerOffset, rotation: pose.rotation, scale: pose.scale,
        scaleX: (pose.scaleX === undefined ? 100 : pose.scaleX) * (frame.scaleX === undefined ? 1 : frame.scaleX / (pose.scaleX || 100)),
        scaleY: (pose.scaleY === undefined ? 100 : pose.scaleY) * (frame.scaleY === undefined ? 1 : frame.scaleY / (pose.scaleY || 100)),
        opacity: pose.opacity, ...(original && original.easing ? { easing: original.easing } : {}) };
    });
    const beforeSaved = before.map((frame) => Object.assign({}, frame));
    const afterSaved = after.map((frame) => Object.assign({}, frame));
    let state = 'ready';
    return Object.freeze({
      beforeFrames: Object.freeze(beforeSaved.map((f) => Object.freeze(Object.assign({}, f)))),
      afterFrames: Object.freeze(afterSaved.map((f) => Object.freeze(Object.assign({}, f)))),
      get state() { return state; },
      apply() {
        if (state !== 'ready' || !sameFrames(track.frames, beforeSaved)) return false;
        track.frames = afterSaved.map((f) => Object.assign({}, f)); state = 'applied'; return true;
      },
      undo() {
        if (state !== 'applied' || !sameFrames(track.frames, afterSaved)) return false;
        track.frames = beforeSaved.map((f) => Object.assign({}, f)); state = 'undone'; return true;
      },
      redo() {
        if (state !== 'undone' || !sameFrames(track.frames, beforeSaved)) return false;
        track.frames = afterSaved.map((f) => Object.assign({}, f)); state = 'applied'; return true;
      }
    });
  }

  return Object.freeze({ VERSION, POSE_KEYS, DEFAULT_POSE, LIMITS, MATERIALS, simulate, createBakePlan });
});
