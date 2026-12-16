'use strict';

// The number inputs remain the editor's source of truth. Sliders and arrow
// buttons write through their existing input event path; none adds a keyframe.
const sliderProfiles = {
  x: { min: -100, max: 100, step: 0.1, unit: 'unidade SVG', label: 'Posição X' },
  y: { min: -100, max: 100, step: 0.1, unit: 'unidade SVG', label: 'Posição Y' },
  rotation: { min: -180, max: 180, step: 0.1, unit: 'graus', label: 'Rotação' },
  scale: { min: 1, max: 300, step: 0.1, unit: '%', label: 'Escala' },
  opacity: { min: 0, max: 100, step: 0.1, unit: '%', label: 'Opacidade' }
};

const sliderFormat = value => {
  const n = Number(value);
  if (!Number.isFinite(n)) return '0';
  return (Object.is(n, -0) ? '0' : n.toFixed(2).replace(/\.?0+$/, '')).replace('.', ',');
};

const makeArrowControls = (range, profile) => {
  const group = document.createElement('div');
  group.className = 'precision-arrows';
  group.setAttribute('role', 'group');
  group.setAttribute('aria-label', `Ajuste por setas: ${profile.label}`);

  const makeButton = (direction, symbol, verb) => {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'precision-arrow';
    button.dataset.direction = String(direction);
    button.setAttribute('aria-label', `${verb} ${profile.label} em ${sliderFormat(profile.step)} ${profile.unit}`);
    button.title = button.getAttribute('aria-label');
    button.textContent = symbol;
    return button;
  };

  const decrement = makeButton(-1, profile.label === 'Posição Y' ? '▲' : '◀', 'Diminuir');
  const increment = makeButton(1, profile.label === 'Posição Y' ? '▼' : '▶', 'Aumentar');
  const step = document.createElement('span');
  step.className = 'precision-step';
  step.textContent = `Passo: ${sliderFormat(profile.step)} ${profile.unit}`;
  step.setAttribute('aria-hidden', 'true');
  group.append(decrement, step, increment);
  group.hidden = true;
  range.insertAdjacentElement('afterend', group);
  const toggle = document.createElement('button');
  toggle.type = 'button'; toggle.className = 'precision-toggle'; toggle.textContent = 'Setas';
  toggle.setAttribute('aria-label', `Abrir setas: ${profile.label}`); toggle.setAttribute('aria-expanded', 'false');
  const label = range.closest('.property-control').querySelector('label');
  label.append(' ', toggle);
  toggle.addEventListener('click', e => {
    e.preventDefault(); e.stopPropagation();
    const opening = group.hidden;
    document.querySelectorAll('.precision-arrows').forEach(g => { g.hidden = true; });
    document.querySelectorAll('.precision-toggle').forEach(b => b.setAttribute('aria-expanded', 'false'));
    group.hidden = !opening; toggle.setAttribute('aria-expanded', String(opening));
  });
  return { group, decrement, increment, toggle };
};

const propertySliders = [...document.querySelectorAll('[data-slider-prop]')].map(range => {
  const prop = range.dataset.sliderProp;
  const field = fields.find(input => input.dataset.prop === prop);
  const output = document.querySelector('#value-' + prop);
  const toggle = document.querySelector('[data-number-for="' + field.id + '"]');
  const profile = sliderProfiles[prop] || { min: -100, max: 100, step: 0.1, unit: '', label: prop };
  const arrows = makeArrowControls(range, profile);
  range.min = String(profile.min);
  range.max = String(profile.max);
  range.step = String(profile.step);
  return { prop, range, field, output, toggle, profile, arrows };
});

const syncPropertySliders = (expandForEditedValue = true) => {
  for (const control of propertySliders) {
    const value = Number(control.field.value);
    if (!Number.isFinite(value)) continue;
    // An explicit numeric edit (or selecting a pose already outside the natural
    // range) may extend translation/rotation bounds. Slider and arrow gestures
    // never do, so merely touching an endpoint cannot recalibrate sensitivity.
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

let writingFromPrecisionControl = false;

const setPropertyControlsEnabled = () => {
  for (const control of propertySliders) {
    const enabled = Boolean(selected);
    control.range.disabled = !enabled;
    control.toggle.disabled = !enabled;
    control.arrows.decrement.disabled = !enabled;
    control.arrows.increment.disabled = !enabled;
  }
};

const writeProperty = (control, value) => {
  if (!Number.isFinite(value)) return;
  const min = control.field.min === '' ? -Infinity : Number(control.field.min);
  const max = control.field.max === '' ? Infinity : Number(control.field.max);
  const bounded = Math.min(max, Math.max(min, value));
  control.field.value = String(Number(bounded.toFixed(8)));
  writingFromPrecisionControl = true;
  try { control.field.dispatchEvent(new Event('input', { bubbles: true })); }
  finally { writingFromPrecisionControl = false; }
  control.output.value = sliderFormat(control.field.value);
  control.output.textContent = sliderFormat(control.field.value);
};

for (const control of propertySliders) {
  control.range.addEventListener('input', () => {
    if (!selected) return;
    writeProperty(control, Number(control.range.value));
  });

  control.field.addEventListener('input', () => syncPropertySliders(!writingFromPrecisionControl));
  for (const button of [control.arrows.decrement, control.arrows.increment]) {
    button.addEventListener('click', () => {
      if (!selected) return;
      const current = Number(control.field.value);
      if (!Number.isFinite(current)) return;
      const direction = Number(button.dataset.direction);
      writeProperty(control, current + direction * control.profile.step);
    });
  }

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
