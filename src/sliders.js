'use strict';

// Numeric inputs remain optional. Sliders and numeric edits share the editor's
// input event path; neither adds a keyframe until the user requests one.
const sliderProfiles = {
  x: { min: -100, max: 100, step: 0.1 },
  y: { min: -100, max: 100, step: 0.1 },
  rotation: { min: -180, max: 180, step: 0.1 },
  scale: { min: 1, max: 300, step: 0.1 },
  opacity: { min: 0, max: 100, step: 0.1 }
};

const sliderFormat = value => {
  const n = Number(value);
  if (!Number.isFinite(n)) return '0';
  return (Object.is(n, -0) ? '0' : n.toFixed(2).replace(/\.?0+$/, '')).replace('.', ',');
};

const propertySliders = [...document.querySelectorAll('[data-slider-prop]')].map(range => {
  const prop = range.dataset.sliderProp;
  const field = fields.find(input => input.dataset.prop === prop);
  const output = document.querySelector('#value-' + prop);
  const toggle = document.querySelector('[data-number-for="' + field.id + '"]');
  const profile = sliderProfiles[prop] || { min: -100, max: 100, step: 0.1 };
  range.min = String(profile.min);
  range.max = String(profile.max);
  range.step = String(profile.step);
  return { prop, range, field, output, toggle, profile };
});

const syncPropertySliders = (expandForEditedValue = true) => {
  for (const control of propertySliders) {
    const value = Number(control.field.value);
    if (!Number.isFinite(value)) continue;
    // An explicit numeric edit (or selecting a pose already outside the natural
    // range) may extend translation/rotation bounds. Slider gestures never do,
    // so touching an endpoint cannot recalibrate sensitivity.
    if (expandForEditedValue && control.prop !== 'scale' && control.prop !== 'opacity') {
      const min = Number(control.range.min), max = Number(control.range.max);
      if (value < min || value > max) {
        const span = Math.max(max - min, Math.abs(value) * 0.5, 100);
        control.range.min = String(Math.floor(Math.min(min, value - span * 0.35) * 10) / 10);
        control.range.max = String(Math.ceil(Math.max(max, value + span * 0.35) * 10) / 10);
      }
    }
    if (Math.abs(Number(control.range.value) - value) > 0.005) control.range.value = String(value);
    const formatted = sliderFormat(value);
    control.output.value = formatted;
    control.output.textContent = formatted;
  }
};

let writingFromSlider = false;

const setPropertyControlsEnabled = () => {
  for (const control of propertySliders) {
    const enabled = Boolean(selected);
    control.range.disabled = !enabled;
    control.toggle.disabled = !enabled;
  }
};

const writeProperty = (control, value) => {
  if (!Number.isFinite(value)) return;
  const min = control.field.min === '' ? -Infinity : Number(control.field.min);
  const max = control.field.max === '' ? Infinity : Number(control.field.max);
  const bounded = Math.min(max, Math.max(min, value));
  control.field.value = String(Number(bounded.toFixed(8)));
  writingFromSlider = true;
  try { control.field.dispatchEvent(new Event('input', { bubbles: true })); }
  finally { writingFromSlider = false; }
  control.output.value = sliderFormat(control.field.value);
  control.output.textContent = sliderFormat(control.field.value);
};

for (const control of propertySliders) {
  control.range.addEventListener('input', () => {
    if (!selected) return;
    writeProperty(control, Number(control.range.value));
  });

  control.field.addEventListener('input', () => syncPropertySliders(!writingFromSlider));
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
window.setInterval(() => { setPropertyControlsEnabled(); syncPropertySliders(false); }, 100);
