'use strict';

// MUPI: property-scoped, non-destructive uniform offsets across one selected track.
(() => {
  const aside = document.querySelector('main > aside');
  if (!aside) return;

  const specs = {
    x: { label: 'X', unit: 'unidades SVG', deltaUnit: 'unidades SVG' },
    y: { label: 'Y', unit: 'unidades SVG', deltaUnit: 'unidades SVG' },
    rotation: { label: 'Rotação', unit: '°', deltaUnit: '°' },
    scale: { label: 'Escala', unit: 'pontos de escala (%)', deltaUnit: 'pontos de escala (%)', min: 1, max: 1000 },
    scaleX: { label: 'Deformação horizontal', unit: '%', deltaUnit: 'pontos percentuais', min: 10, max: 300 },
    scaleY: { label: 'Deformação vertical', unit: '%', deltaUnit: 'pontos percentuais', min: 10, max: 300 },
    opacity: { label: 'Opacidade', unit: '%', deltaUnit: 'pontos percentuais', min: 0, max: 100 }
  };
  const props = Object.keys(specs);
  const panel = document.createElement('section');
  panel.id = 'mupi-panel';
  panel.className = 'mupi-panel';
  panel.innerHTML = `
    <h3>MUPI · offset uniforme</h3>
    <p class="mupi-help">Escolha uma propriedade para editar. O mesmo delta será somado a todos os quadros, sem mudar tempos nem outras propriedades.</p>
    <p id="mupi-selection" class="mupi-selection">Nenhum objeto selecionado</p>
    <fieldset class="mupi-property-picker" id="mupi-property-picker" disabled>
      <legend>Propriedade do MUPI</legend>
      <div class="mupi-property-buttons" role="group" aria-label="Propriedade a editar">
        ${props.map(prop => `<button type="button" class="mupi-property" data-mupi-prop="${prop}" aria-pressed="false">${specs[prop].label}</button>`).join('')}
      </div>
      <button type="button" id="mupi-clear-property" class="mupi-clear-property" disabled>Limpar propriedade</button>
    </fieldset>
    <p id="mupi-classification" class="mupi-classification">Selecione um objeto para analisar.</p>
    <div class="mupi-values" aria-live="polite"><span id="mupi-current-label">Valor atual</span><output id="mupi-base">—</output><span id="mupi-proposed-label">Valor proposto</span><output id="mupi-proposed">—</output></div>
    <button id="mupi-enter" type="button" class="mupi-enter" disabled>Entrar no modo MUPI</button>
    <div id="mupi-editor" hidden>
      <label for="mupi-delta-range"><span id="mupi-delta-label">Delta</span> <output id="mupi-delta-readout">0</output></label>
      <input id="mupi-delta-range" type="range" min="-100" max="100" step="0.1" value="0" disabled aria-label="Delta da propriedade MUPI">
      <div class="mupi-number-row"><button id="mupi-number-toggle" type="button" aria-expanded="false" disabled>Editar número</button><input id="mupi-delta-number" type="number" step="any" value="0" inputmode="decimal" hidden disabled aria-label="Delta numérico da propriedade MUPI"></div>
      <p id="mupi-preview-note" class="mupi-preview-note" aria-live="polite"></p>
      <div class="mupi-actions"><button id="mupi-apply" type="button" class="primary" disabled>Aplicar</button><button id="mupi-cancel" type="button">Cancelar</button></div>
    </div>`;
  const properties = aside.querySelector('.property-controls');
  const tabs = document.createElement('div');
  tabs.className = 'mupi-tabs';
  tabs.setAttribute('role', 'group');
  tabs.setAttribute('aria-label', 'Escolher painel');
  tabs.innerHTML = '<button type="button" id="view-properties" aria-pressed="true">Propriedades</button><button type="button" id="view-mupi" aria-pressed="false">MUPI</button>';
  aside.querySelector('#selection').insertAdjacentElement('afterend', tabs);
  panel.hidden = true;
  aside.append(panel);
  const propertiesTab = tabs.querySelector('#view-properties');
  const mupiTab = tabs.querySelector('#view-mupi');
  let active = null;
  let delta = 0;
  let invalidDelta = false;
  let property = null;
  let lastTrack = selected;

  function showPanel(showMupi) {
    if (!showMupi && active) cancel(false);
    window.TracePropertySelection?.clear();
    if (!showMupi) property = null;
    panel.hidden = !showMupi;
    properties.hidden = showMupi;
    propertiesTab.setAttribute('aria-pressed', String(!showMupi));
    mupiTab.setAttribute('aria-pressed', String(showMupi));
    if (showMupi) updateIdle();
  }
  propertiesTab.addEventListener('click', () => showPanel(false));
  mupiTab.addEventListener('click', () => showPanel(true));

  const enterButton = panel.querySelector('#mupi-enter');
  const editor = panel.querySelector('#mupi-editor');
  const range = panel.querySelector('#mupi-delta-range');
  const number = panel.querySelector('#mupi-delta-number');
  const numberToggle = panel.querySelector('#mupi-number-toggle');
  const applyButton = panel.querySelector('#mupi-apply');
  const baseOutput = panel.querySelector('#mupi-base');
  const proposedOutput = panel.querySelector('#mupi-proposed');
  const deltaOutput = panel.querySelector('#mupi-delta-readout');
  const selectionOutput = panel.querySelector('#mupi-selection');
  const classification = panel.querySelector('#mupi-classification');
  const previewNote = panel.querySelector('#mupi-preview-note');
  const picker = panel.querySelector('#mupi-property-picker');
  const clearPropertyButton = panel.querySelector('#mupi-clear-property');
  const propButtons = [...panel.querySelectorAll('[data-mupi-prop]')];

  const fmt = value => (Object.is(Number(value), -0) ? 0 : Number(value)).toFixed(2).replace(/\.?0+$/, '').replace('.', ',');
  const isPanelTarget = target => !!target?.closest?.('#mupi-panel');
  const frameValue = (track, prop) => at(track, Number(time.value))[prop];
  const framesValid = track => !!track && Array.isArray(track.frames) && track.frames.length > 0 && track.frames.every(frame => frame && props.every(key => Number.isFinite(normalizeFrame(frame)[key])));
  const boundsFor = (track, prop) => {
    const spec = specs[prop];
    if (spec.min === undefined) return { min: -Number.MAX_VALUE, max: Number.MAX_VALUE };
    let min = -Infinity, max = Infinity;
    for (const frame of track.frames) {
      const value = normalizeFrame(frame)[prop];
      min = Math.max(min, spec.min - value);
      max = Math.min(max, spec.max - value);
    }
    return { min, max };
  };
  const analyzed = (track, prop) => {
    let constant = 0, dynamic = 0;
    for (let i = 1; i < track.frames.length; i++) {
      if (normalizeFrame(track.frames[i])[prop] === normalizeFrame(track.frames[i - 1])[prop]) constant++;
      else dynamic++;
    }
    const animated = dynamic > 0;
    const summary = `${constant} trecho(s) constante(s) e ${dynamic} dinâmico(s)`;
    const label = specs[prop].label;
    return { animated, text: animated
      ? `${label} dinâmico(a) · ${summary}. O offset uniforme preserva a trajetória e os tempos.`
      : `${label} constante · ${summary}. O mesmo offset será somado a todos os quadros.` };
  };
  const propertyName = () => property ? `${specs[property].label} (${specs[property].unit})` : 'nenhuma propriedade escolhida';

  function syncPropertyPicker() {
    picker.disabled = !selected;
    clearPropertyButton.disabled = !selected || !property;
    propButtons.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.mupiProp === property)));
  }

  function updateIdle() {
    const track = selected;
    syncPropertyPicker();
    enterButton.disabled = !track || !property || !!active;
    if (active) return;
    selectionOutput.textContent = track ? ($('#selection').textContent.replace(/^Selecionado:\s*/, '')) : 'Nenhum objeto selecionado';
    if (!track) {
      classification.textContent = 'Selecione um objeto para analisar.';
      baseOutput.textContent = proposedOutput.textContent = '—';
      return;
    }
    if (!property) {
      classification.textContent = 'Escolha explicitamente X, Y, rotação, escala ou opacidade para habilitar a edição.';
      baseOutput.textContent = proposedOutput.textContent = '—';
      return;
    }
    const result = analyzed(track, property);
    classification.textContent = result.text;
    const val = frameValue(track, property);
    baseOutput.textContent = `${fmt(val)} ${specs[property].unit}`;
    proposedOutput.textContent = `${fmt(val)} ${specs[property].unit}`;
  }

  function validDelta(value, track = active?.track || selected, prop = property) {
    if (!Number.isFinite(value) || !track || !prop || !framesValid(track)) return false;
    const bounds = boundsFor(track, prop);
    if (value < bounds.min || value > bounds.max) return false;
    return track.frames.every(frame => Number.isFinite(normalizeFrame(frame)[prop] + value));
  }

  function drawPreview() {
    if (!active) return;
    const { track, prop } = active;
    if (!track.outer.isConnected || selected !== track || !svg?.contains(track.outer)) {
      cancel(false);
      updateIdle();
      return;
    }
    const pose = at(track, Number(time.value));
    const previewValue = pose[prop] + delta;
    if (!Number.isFinite(previewValue) || !validDelta(delta, track, prop)) {
      invalidDelta = true;
      applyButton.disabled = true;
      previewNote.textContent = `Delta inválido para ${specs[prop].label}; nenhum valor será aplicado.`;
      return;
    }
    apply(track, { ...pose, [prop]: previewValue });
    pivotAPI.render();
    const base = normalizeFrame(track.frames[0])[prop];
    baseOutput.textContent = `${fmt(pose[prop])} ${specs[prop].unit}`;
    proposedOutput.textContent = `${fmt(previewValue)} ${specs[prop].unit}`;
    deltaOutput.textContent = `${fmt(delta)} ${specs[prop].deltaUnit}`;
    previewNote.textContent = `Prévia segura · ${specs[prop].label} no quadro atual: ${fmt(pose[prop])} → ${fmt(previewValue)} ${specs[prop].unit}. No primeiro quadro: ${fmt(base)} → ${fmt(base + delta)} ${specs[prop].unit}. ${analyzed(track, prop).animated ? 'A trajetória inteira será mantida.' : 'O valor constante será deslocado uniformemente.'}`;
    applyButton.disabled = delta === 0 || invalidDelta;
  }

  function setDelta(value, source = 'range') {
    const parsed = typeof value === 'number' ? value : (String(value).trim() === '' ? NaN : Number(value));
    const track = active?.track || selected;
    if (!validDelta(parsed, track, property)) {
      invalidDelta = true;
      applyButton.disabled = true;
      previewNote.textContent = `Valor rejeitado: ${specs[property]?.label || 'propriedade'} precisa permanecer dentro dos limites em todos os quadros. O projeto não foi alterado.`;
      if (source === 'range') number.value = String(parsed);
      return false;
    }
    invalidDelta = false;
    delta = parsed;
    if (track && property) {
      const bounds = boundsFor(track, property);
      const isBounded = specs[property].min !== undefined;
      const extent = Math.max(100, Math.abs(delta));
      range.min = String(Math.max(isBounded ? bounds.min : -extent, -1000000));
      range.max = String(Math.min(isBounded ? bounds.max : extent, 1000000));
      range.value = String(delta);
      number.min = String(bounds.min);
      number.max = String(bounds.max);
      number.value = String(delta);
    }
    deltaOutput.textContent = `${fmt(delta)} ${property ? specs[property].deltaUnit : ''}`.trim();
    if (active) drawPreview();
    return true;
  }

  function resetPreviewControls() {
    active = null;
    delta = 0;
    invalidDelta = false;
    editor.hidden = true;
    enterButton.textContent = 'Entrar no modo MUPI';
    enterButton.setAttribute('aria-pressed', 'false');
    panel.classList.remove('is-active');
    range.value = '0';
    range.disabled = true;
    number.disabled = true;
    numberToggle.disabled = true;
    number.hidden = true;
    numberToggle.setAttribute('aria-expanded', 'false');
    numberToggle.textContent = 'Editar número';
    number.value = '0';
    deltaOutput.textContent = '0';
  }

  function cancel(announce = true) {
    if (!active) return false;
    const { track } = active;
    resetPreviewControls();
    if (track?.outer?.isConnected && svg?.contains(track.outer)) {
      apply(track, at(track, Number(time.value)));
      if (selected === track) syncFields();
    }
    pivotAPI.render();
    if (announce) msg('Prévia MUPI cancelada; projeto e histórico intactos.');
    updateIdle();
    return true;
  }

  function clearProperty() {
    if (active) cancel(false);
    property = null;
    updateIdle();
  }

  function selectProperty(prop) {
    if (!selected || !specs[prop]) return;
    if (active) cancel(false);
    property = property === prop ? null : prop;
    updateIdle();
  }

  function openForProperty(prop) {
    if (!selected || !specs[prop] || window.TracePropertySelection?.selected() !== prop) return;
    if (window.TraceAnimatorGestureRecording?.armed) {
      msg('Finalize ou cancele a gravação antes de abrir o MUPI.');
      return;
    }
    if (active) cancel(false);
    showPanel(true);
    property = prop;
    updateIdle();
    propButtons.find(button => button.dataset.mupiProp === prop)?.focus({ preventScroll: true });
  }

  function enter() {
    if (!selected || !property) { updateIdle(); return; }
    if (window.TraceAnimatorGestureRecording?.armed) {
      msg('Finalize ou cancele a gravação antes de entrar no MUPI.');
      return;
    }
    if (!framesValid(selected)) { msg('Não foi possível iniciar: a trilha contém valores inválidos.'); return; }
    stop();
    const track = selected;
    refresh();
    active = { track, prop: property };
    delta = 0;
    invalidDelta = false;
    editor.hidden = false;
    enterButton.textContent = 'MUPI ativo';
    enterButton.setAttribute('aria-pressed', 'true');
    enterButton.disabled = true;
    panel.classList.add('is-active');
    panel.querySelector('#mupi-delta-label').textContent = `Delta de ${specs[property].label} (${specs[property].deltaUnit})`;
    range.disabled = number.disabled = numberToggle.disabled = false;
    numberToggle.disabled = false;
    setDelta(0);
    selectionOutput.textContent = $('#selection').textContent.replace(/^Selecionado:\s*/, '');
    classification.textContent = analyzed(track, property).text;
    msg(`MUPI: ajuste ${specs[property].label}; nada muda no projeto até Aplicar.`);
    drawPreview();
  }

  function commit() {
    if (!active || !selected || selected !== active.track || invalidDelta || delta === 0 || !validDelta(delta, active.track, active.prop)) return;
    const { track, prop } = active;
    const amount = delta;
    const staged = track.frames.map(frame => { const normalized = normalizeFrame(frame); return { ...normalized, [prop]: normalized[prop] + amount }; });
    if (!staged.every(frame => Number.isFinite(frame[prop]) && (specs[prop].min === undefined || (frame[prop] >= specs[prop].min && frame[prop] <= specs[prop].max)))) {
      invalidDelta = true;
      applyButton.disabled = true;
      previewNote.textContent = `Aplicação rejeitada: ${specs[prop].label} excederia um limite em algum quadro.`;
      return;
    }
    apply(track, at(track, Number(time.value)));
    resetPreviewControls();
    const originalFrames = track.frames;
    try {
      historyAPI.performUndoable(`MUPI: offset ${specs[prop].label}`, () => {
        track.frames = staged;
        refresh();
      });
      msg(`MUPI aplicado: ${fmt(amount)} ${specs[prop].deltaUnit} somados a ${specs[prop].label} em todos os quadros.`);
    } catch (error) {
      track.frames = originalFrames;
      refresh();
      msg('Não foi possível aplicar o MUPI: ' + (error?.message || 'erro inesperado'));
    }
    updateIdle();
  }

  propButtons.forEach(button => button.addEventListener('click', () => selectProperty(button.dataset.mupiProp)));
  document.addEventListener('ta:mupi-open', event => openForProperty(event.detail?.prop));
  clearPropertyButton.addEventListener('click', clearProperty);
  enterButton.addEventListener('click', enter);
  panel.querySelector('#mupi-cancel').addEventListener('click', () => cancel(true));
  applyButton.addEventListener('click', commit);
  range.addEventListener('input', () => setDelta(range.value, 'range'));
  number.addEventListener('input', () => setDelta(number.value, 'number'));
  numberToggle.addEventListener('click', () => {
    const show = number.hidden;
    number.hidden = !show;
    numberToggle.setAttribute('aria-expanded', String(show));
    numberToggle.textContent = show ? 'Ocultar número' : 'Editar número';
    if (show) { number.value = String(delta); number.focus(); }
  });

  document.addEventListener('ta:selection', () => {
    const track = selected;
    if (track !== lastTrack) {
      if (active) cancel(false);
      property = null;
      lastTrack = track;
    }
    updateIdle();
  });
  document.addEventListener('ta:render', () => {
    if (!selected) {
      if (active) cancel(false);
      if (property) { property = null; lastTrack = null; }
    }
    if (active) drawPreview(); else updateIdle();
  });

  // Outside actions cancel the draft first; they never commit it.
  for (const type of ['click', 'pointerdown', 'mousedown', 'input', 'change', 'keydown']) {
    document.addEventListener(type, event => {
      if (!active || isPanelTarget(event.target)) return;
      cancel(false);
    }, true);
  }
  window.addEventListener('blur', () => cancel(false));
  updateIdle();
})();
