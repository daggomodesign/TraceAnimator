'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const Gravity = require('../src/gravity-simulation.js');
const pose = (t, extra = {}) => ({t,x:0,y:0,rotation:0,scale:100,scaleX:120,scaleY:80,opacity:100,...extra});

test('gravity preview creates bounded axis squash at floor impact', () => {
  const sim = Gravity.simulate({frames:[pose(0)],duration:2,fps:60,gravity:200,groundY:100,radius:10,mass:1,material:'rubber'});
  assert.ok(sim.frames.some(f => f.impactVelocity > 0));
  assert.ok(sim.frames.every(f => f.y <= 90 + 1e-9));
  assert.ok(sim.frames.some(f => f.squash > 0));
  const impact = sim.frames.reduce((a,b) => b.squash > a.squash ? b : a);
  assert.ok(impact.scaleX > 120 && impact.scaleY < 80);
  assert.equal(sim.supportsSquashStretch,true);
});

test('mass affects estimated impact squash, not free-fall trajectory; material changes response', () => {
  const run = (mass, material='rubber') => Gravity.simulate({frames:[pose(0)],duration:2,fps:60,gravity:100,groundY:100,radius:5,mass,material});
  const light=run(.01), heavy=run(1), wood=run(1,'wood');
  assert.deepEqual(light.frames.map(f=>f.y),heavy.frames.map(f=>f.y));
  assert.ok(Math.max(...heavy.frames.map(f=>f.squash)) > Math.max(...light.frames.map(f=>f.squash)));
  assert.ok(Math.max(...heavy.frames.map(f=>f.squash)) > Math.max(...wood.frames.map(f=>f.squash)));
});

test('bake keeps existing key times, axis values and easing; apply/undo/redo guarded', () => {
  const track={frames:[pose(0,{x:2,easing:'ease-in'}),pose(.35,{x:9,scaleX:145,scaleY:70}),pose(1,{x:12})]};
  const original=structuredClone(track.frames);
  const samplePose=t => ({...pose(t),x:2+10*t,y:0,scaleX:t<.35?120+(145-120)*t/.35:145,scaleY:t<.35?80-(10*t/.35):70});
  const sim=Gravity.simulate({frames:track.frames.map(f=>({...f})),samplePose,duration:1,fps:24,gravity:200,groundY:100,radius:8});
  const plan=Gravity.createBakePlan(track,sim,{samplePose});
  assert.deepEqual(track.frames,original);
  for(const f of original) assert.ok(plan.afterFrames.some(b=>b.t===f.t),`missing original key time ${f.t}`);
  const preserved=plan.afterFrames.find(f=>f.t===.35);
  assert.equal(preserved.scaleX,145);
  assert.equal(preserved.scaleY,70);
  assert.ok(plan.afterFrames.some(f=>f.scaleX>145 && f.scaleY<70),'impact squash is baked into sampled frames');
  assert.equal(plan.afterFrames[0].easing,'ease-in');
  assert.equal(plan.apply(),true); assert.equal(plan.undo(),true); assert.deepEqual(track.frames,original);
  assert.equal(plan.redo(),true);
  const stale={frames:[pose(0)]}; const stalePlan=Gravity.createBakePlan(stale,Gravity.simulate({frames:stale.frames,duration:1,fps:2,groundY:100}));
  stale.frames[0].x=3; assert.equal(stalePlan.apply(),false);
});

test('invalid simulation inputs fail closed', () => {
  assert.throws(()=>Gravity.simulate({frames:[pose(0)],duration:0,groundY:10}),RangeError);
  assert.throws(()=>Gravity.simulate({frames:[pose(0)],duration:1,groundY:10,material:'glass'}),/Unknown material/);
});
