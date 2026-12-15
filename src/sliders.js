'use strict';

// The number inputs remain the editor's source of truth. Sliders write through
// them using the existing input event path, so selection/playback/timeline keep
// one consistent rendering and no keyframe is added implicitly.
const propertySliders = [...document.querySelectorAll('[data-slider-prop]')].map(range => {
  const prop = range.dataset.sliderProp;
  const field = fields.find(input => input.dataset.prop === prop);
  const output = document.querySelector('#value-' + prop);
  const toggle = document.querySelector('[data-number-for="' + field.id + '"]');
  const initial = prop === 'scale' ? [1, 1000] : prop === 'opacity' ? [0, 100] : prop === 'rotation' ? [-180, 180] : [-250, 250];
  range.min = initial[0];
  range.max = initial[1];
  range.step = '0.01';
  return { prop, range, field, output, toggle };
});

const sliderFormat = value => {
  const n = Number(value);
  if (!Number.isFinite(n)) return '0';
  return (Object.is(n, -0) ? '0' : n.toFixed(2).replace(/\.?0+$/, '')).replace('.', ',');
};

const widenSliderIfNeeded = (control, value) => {
  if (!Number.isFinite(value) || control.prop === 'scale' || control.prop === 'opacity') return;
  const min = Number(control.range.min), max = Number(control.range.max);
  if (value < min || value > max) {
    const span = Math.max(max - min, Math.abs(value) * 0.5, 100);
    control.range.min = String(Math.floor(Math.min(min, value - span * 0.35) * 10) / 10);
    control.range.max = String(Math.ceil(Math.max(max, value + span * 0.35) * 10) / 10);
  }
};

const extendSliderAtEdge = (control, value) => {
  if (control.prop === 'scale' || control.prop === 'opacity') return;
  const min = Number(control.range.min), max = Number(control.range.max), span = Math.max(max - min, 100);
  if (value >= max - 0.011) control.range.max = String(Math.ceil((max + span * 0.6) * 10) / 10);
  else if (value <= min + 0.011) control.range.min = String(Math.floor((min - span * 0.6) * 10) / 10);
  else return;
  control.range.value = String(value);
};

const syncPropertySliders = () => {
  for (const control of propertySliders) {
    const value = Number(control.field.value);
    if (!Number.isFinite(value)) continue;
    widenSliderIfNeeded(control, value);
    if (Math.abs(Number(control.range.value) - value) > 0.005) control.range.value = String(value);
    control.output.value = sliderFormat(value);
    control.output.textContent = sliderFormat(value);
  }
};

const setPropertyControlsEnabled = () => {
  for (const control of propertySliders) {
    control.range.disabled = !selected;
    control.toggle.disabled = !selected;
  }
};

for (const control of propertySliders) {
  control.range.addEventListener('input', () => {
    if (!selected) return;
    const value = Number(control.range.value);
    extendSliderAtEdge(control, value);
    control.field.value = String(value);
    control.field.dispatchEvent(new Event('input', { bubbles: true }));
    control.output.value = sliderFormat(value);
    control.output.textContent = sliderFormat(value);
  });

  control.field.addEventListener('input', syncPropertySliders);
  control.toggle.addEventListener('click', () => {
    const opening = control.field.hidden;
    control.field.hidden = !opening;
    control.toggle.setAttribute('aria-expanded', String(opening));
    control.toggle.textContent = opening ? 'Ocultar número' : 'Editar número';
    if (opening) control.field.focus();
  });
}

document.addEventListener('ta:selection', () => {
  setPropertyControlsEnabled();
  syncPropertySliders();
});
document.querySelector('#time').addEventListener('input', syncPropertySliders);
setPropertyControlsEnabled();
syncPropertySliders();
// Playback and key navigation update fields in refresh() without emitting input;
// this small poll keeps the visible controls in sync without editing any core file.
window.setInterval(() => { setPropertyControlsEnabled(); syncPropertySliders(); }, 100);
