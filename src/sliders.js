'use strict';

// One deliberately selected property at a time. A disabled native range cannot
// be changed by touch-scrolling the panel or by an accidental brush of a thumb.
const sliderProfiles = {
  x: { min: -100, max: 100, step: 0.1 },
  y: { min: -100, max: 100, step: 0.1 },
  rotation: { min: -180, max: 180, step: 0.1 },
  scale: { min: 1, max: 300, step: 0.1 },
  scaleX: { min: 10, max: 300, step: 0.1 },
  scaleY: { min: 10, max: 300, step: 0.1 },
  opacity: { min: 0, max: 100, step: 0.1 }
};
const sliderFormat = value => {
  const n = Number(value);
  if (!Number.isFinite(n)) return '0';
  return (Object.is(n, -0) ? '0' : n.toFixed(2).replace(/\.?0+$/, '')).replace('.', ',');
};
const controlsRoot = document.querySelector('.property-controls');
let selectedProperty = null;
const propertySliders = [...document.querySelectorAll('[data-slider-prop]')].map(range => {
  const prop = range.dataset.sliderProp;
  const field = fields.find(input => input.dataset.prop === prop);
  const output = document.querySelector('#value-' + prop);
  const toggle = document.querySelector('[data-number-for="' + field.id + '"]');
  const profile = sliderProfiles[prop] || { min: -100, max: 100, step: 0.1 };
  range.min = String(profile.min); range.max = String(profile.max); range.step = String(profile.step);
  const card = range.closest('.property-control');
  const label = card.querySelector('label');
  const head = document.createElement('div'); head.className = 'property-head';
  label.parentNode.insertBefore(head, label); head.append(label);
  const selectButton = document.createElement('button');
  selectButton.type = 'button'; selectButton.className = 'property-select';
  selectButton.dataset.selectProperty = prop; selectButton.textContent = 'Selecionar';
  selectButton.setAttribute('aria-pressed', 'false'); selectButton.setAttribute('aria-label', 'Selecionar propriedade ' + label.textContent);
  head.append(selectButton);
  const context = document.createElement('div');
  context.className = 'property-context';
  context.hidden = true;
  const contextLabel = document.createElement('span');
  contextLabel.className = 'property-context-label';
  contextLabel.textContent = 'Propriedade selecionada';
  const mupiButton = document.createElement('button');
  mupiButton.type = 'button';
  mupiButton.className = 'property-mupi-open';
  mupiButton.textContent = 'Abrir no MUPI';
  mupiButton.setAttribute('aria-label', 'Abrir ' + label.textContent + ' no MUPI');
  mupiButton.addEventListener('click', () => {
    if (!selected || selectedProperty !== prop) return;
    document.dispatchEvent(new CustomEvent('ta:mupi-open', { detail: { prop } }));
  });
  context.append(contextLabel, mupiButton);
  head.insertAdjacentElement('afterend', context);
  return { prop, range, field, output, toggle, profile, selectButton, context, mupiButton };
});
const propertyActions = document.createElement('div');
propertyActions.className = 'property-actions';
propertyActions.innerHTML = '<button type="button" id="ta-clear-property" disabled>Desselecionar propriedade</button><span class="property-selection-status" aria-live="polite">Nenhuma propriedade selecionada</span>';
controlsRoot?.prepend(propertyActions);

const updateSelectionUI = () => {
  const hasObject = Boolean(selected);
  if (!hasObject) selectedProperty = null;
  for (const control of propertySliders) {
    const active = hasObject && selectedProperty === control.prop;
    control.range.disabled = !active;
    control.field.disabled = !active;
    control.toggle.disabled = !active;
    control.selectButton.disabled = !hasObject;
    control.context.hidden = !active;
    control.mupiButton.disabled = !active;
    control.selectButton.classList.toggle('is-selected', active);
    control.selectButton.closest('.property-control')?.classList.toggle('property-active', active);
    control.selectButton.textContent = active ? 'Selecionada' : 'Selecionar';
    control.selectButton.setAttribute('aria-pressed', String(active));
    control.range.setAttribute('aria-disabled', String(!active));
  }
  const clear = document.querySelector('#ta-clear-property');
  if (clear) clear.disabled = !hasObject || !selectedProperty;
  const status = document.querySelector('.property-selection-status');
  if (status) status.textContent = !hasObject ? 'Selecione um objeto primeiro' : selectedProperty ? 'Propriedade ativa: ' + selectedProperty : 'Nenhuma propriedade selecionada';
};
const selectionAPI = {
  selected: () => selectedProperty,
  select(prop) {
    if (!selected || !propertySliders.some(control => control.prop === prop)) return false;
    selectedProperty = prop;
    document.dispatchEvent(new Event('ta:property-selection'));
    return true;
  },
  clear() {
    selectedProperty = null;
    document.dispatchEvent(new Event('ta:property-selection'));
  }
};
window.TracePropertySelection = selectionAPI;

const syncPropertySliders = (expandForEditedValue = true) => {
  for (const control of propertySliders) {
    const value = Number(control.field.value);
    if (!Number.isFinite(value)) continue;
    if (expandForEditedValue && !['scale','scaleX','scaleY','opacity'].includes(control.prop)) {
      const min = Number(control.range.min), max = Number(control.range.max);
      if (value < min || value > max) {
        const span = Math.max(max - min, Math.abs(value) * 0.5, 100);
        control.range.min = String(Math.floor(Math.min(min, value - span * 0.35) * 10) / 10);
        control.range.max = String(Math.ceil(Math.max(max, value + span * 0.35) * 10) / 10);
      }
    }
    if (Math.abs(Number(control.range.value) - value) > 0.005) control.range.value = String(value);
    const formatted = sliderFormat(value);
    control.output.value = formatted; control.output.textContent = formatted;
  }
};
let writingFromSlider = false;
const writeProperty = (control, value) => {
  if (!selected || selectedProperty !== control.prop || !Number.isFinite(value)) return;
  const min = control.field.min === '' ? -Infinity : Number(control.field.min);
  const max = control.field.max === '' ? Infinity : Number(control.field.max);
  const bounded = Math.min(max, Math.max(min, value));
  control.field.value = String(Number(bounded.toFixed(8)));
  writingFromSlider = true;
  try { control.field.dispatchEvent(new Event('input', { bubbles: true })); }
  finally { writingFromSlider = false; }
  control.output.value = sliderFormat(control.field.value); control.output.textContent = sliderFormat(control.field.value);
};
for (const control of propertySliders) {
  control.selectButton.addEventListener('click', () => selectionAPI.select(control.prop));
  control.range.addEventListener('input', () => writeProperty(control, Number(control.range.value)));
  // A direct/scripted input is gated too; ordinary disabled inputs cannot emit
  // user edits, while valid slider dispatches pass only for their selected prop.
  control.field.addEventListener('input', event => {
    if (!selected || selectedProperty !== control.prop) { event.stopImmediatePropagation(); return; }
    syncPropertySliders(!writingFromSlider);
  }, true);
  control.toggle.addEventListener('click', () => {
    if (!selected || selectedProperty !== control.prop) return;
    const opening = control.field.hidden;
    control.field.hidden = !opening; control.toggle.setAttribute('aria-expanded', String(opening));
    control.toggle.textContent = opening ? 'Ocultar número' : 'Editar número';
    if (opening) control.field.focus();
  });
}
document.querySelector('#ta-clear-property')?.addEventListener('click', () => selectionAPI.clear());
document.addEventListener('ta:selection', () => { selectionAPI.clear(); updateSelectionUI(); syncPropertySliders(); });
document.addEventListener('ta:property-selection', updateSelectionUI);
document.querySelector('#time').addEventListener('input', syncPropertySliders);
updateSelectionUI(); syncPropertySliders();
// Playback and key navigation update fields without input; this sync is display-only.
window.setInterval(() => { updateSelectionUI(); syncPropertySliders(false); }, 100);
