'use strict';

// MUPI: non-destructive preview of a uniform X offset across one selected track.
(() => {
  const aside = document.querySelector('main > aside');
  if (!aside) return;

  const panel = document.createElement('section');
  panel.id = 'mupi-panel';
  panel.className = 'mupi-panel';
  panel.innerHTML = `
    <h3>MUPI · mover posição X</h3>
    <p class="mupi-help">Desloca a posição X do objeto selecionado sem alterar rotação, pivô ou tempos.</p>
    <p id="mupi-selection" class="mupi-selection">Nenhum objeto selecionado</p>
    <p id="mupi-classification" class="mupi-classification">Selecione um objeto para analisar X.</p>
    <div class="mupi-values"><span>Base X</span><output id="mupi-base">—</output><span>Novo X</span><output id="mupi-proposed">—</output></div>
    <button id="mupi-enter" type="button" class="mupi-enter" disabled>Entrar no modo MUPI</button>
    <div id="mupi-editor" hidden>
      <label for="mupi-delta-range">Deslocamento X <output id="mupi-delta-readout">0</output></label>
      <input id="mupi-delta-range" type="range" min="-100" max="100" step="0.1" value="0" aria-label="Deslocamento de posição X">
      <div class="mupi-number-row"><button id="mupi-number-toggle" type="button" aria-expanded="false">Editar número</button><input id="mupi-delta-number" type="number" min="-1000000" max="1000000" step="any" value="0" inputmode="decimal" hidden aria-label="Deslocamento de posição X em unidades SVG"></div>
      <p id="mupi-preview-note" class="mupi-preview-note"></p>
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
  function showPanel(showMupi) {
    if (!showMupi && active) cancel(false);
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
  let active = null;
  let delta = 0;

  const fmt = value => (Object.is(Number(value), -0) ? 0 : Number(value)).toFixed(2).replace(/\.?0+$/, '').replace('.', ',');
  const isPanelTarget = target => !!target?.closest?.('#mupi-panel');
  const currentX = track => at(track, Number(time.value)).x;
  const baselineX = track => track.frames[0].x;
  const analyzed = track => {
    const frames = track.frames;
    let constant = 0, dynamic = 0;
    for (let i = 1; i < frames.length; i++) {
      if (frames[i].x === frames[i - 1].x) constant++;
      else dynamic++;
    }
    const animated = dynamic > 0;
    const summary = `${constant} trecho(s) constante(s) e ${dynamic} dinâmico(s)`;
    return { animated, text: animated
      ? `X animado · ${summary}. O mesmo deslocamento será somado a todos os quadros, preservando a trajetória e os tempos.`
      : `X constante · ${summary}. O mesmo deslocamento será somado a todos os quadros.` };
  };

  function updateIdle() {
    const track = selected;
    enterButton.disabled = !track;
    if (active) return;
    selectionOutput.textContent = track ? ($('#selection').textContent.replace(/^Selecionado:\s*/, '')) : 'Nenhum objeto selecionado';
    if (!track) {
      classification.textContent = 'Selecione um objeto para analisar X.';
      baseOutput.textContent = proposedOutput.textContent = '—';
      return;
    }
    const result = analyzed(track);
    classification.textContent = result.text;
    baseOutput.textContent = fmt(baselineX(track));
    proposedOutput.textContent = fmt(baselineX(track));
  }

  function drawPreview() {
    if (!active) return;
    const { track } = active;
    if (!track.outer.isConnected || selected !== track || !svg?.contains(track.outer)) {
      cancel(false);
      updateIdle();
      return;
    }
    const pose = at(track, Number(time.value));
    apply(track, { ...pose, x: pose.x + delta });
    pivotAPI.render();
    const base = baselineX(track);
    baseOutput.textContent = fmt(base);
    proposedOutput.textContent = fmt(base + delta);
    deltaOutput.textContent = fmt(delta);
    previewNote.textContent = `Prévia segura · X atual ${fmt(currentX(track))}; base prevista ${fmt(base + delta)}. ${analyzed(track).animated ? 'Os movimentos X de todos os quadros serão mantidos.' : 'O mesmo deslocamento será aplicado em todos os quadros.'}`;
    applyButton.disabled = !track || delta === 0;
  }

  function setDelta(value) {
    const parsed = Number(value);
    if (!Number.isFinite(parsed) || Math.abs(parsed) > 1000000) return;
    delta = parsed;
    const extent = Math.max(100, Math.ceil(Math.abs(delta) / 100) * 100);
    range.min = String(-extent);
    range.max = String(extent);
    range.value = String(delta);
    number.value = String(delta);
    deltaOutput.textContent = fmt(delta);
    if (active) drawPreview();
  }

  function enter() {
    if (!selected) { updateIdle(); return; }
    if (window.TraceAnimatorGestureRecording?.armed) {
      msg('Finalize ou cancele a gravação antes de entrar no MUPI.');
      return;
    }
    stop();
    const track = selected;
    // Discard any transient field pose before taking the preview baseline.
    refresh();
    active = { track };
    delta = 0;
    editor.hidden = false;
    enterButton.textContent = 'MUPI ativo';
    enterButton.setAttribute('aria-pressed', 'true');
    panel.classList.add('is-active');
    setDelta(0);
    selectionOutput.textContent = $('#selection').textContent.replace(/^Selecionado:\s*/, '');
    classification.textContent = analyzed(track).text;
    msg('MUPI: ajuste X na prévia; o projeto só muda ao tocar em Aplicar.');
    drawPreview();
  }

  function closeMode() {
    active = null;
    delta = 0;
    editor.hidden = true;
    enterButton.textContent = 'Entrar no modo MUPI';
    enterButton.setAttribute('aria-pressed', 'false');
    panel.classList.remove('is-active');
    range.value = '0';
    number.value = '0';
    deltaOutput.textContent = '0';
    updateIdle();
  }

  function cancel(announce = true) {
    if (!active) return false;
    const { track } = active;
    closeMode();
    if (track?.outer?.isConnected && svg?.contains(track.outer)) {
      apply(track, at(track, Number(time.value)));
      if (selected === track) syncFields();
    }
    pivotAPI.render();
    if (announce) msg('Prévia MUPI cancelada; o projeto e o histórico ficaram intactos.');
    return true;
  }

  function commit() {
    if (!active || !selected || selected !== active.track || !active.track.outer.isConnected || delta === 0) return;
    const { track } = active;
    const amount = delta;
    // Restore the real pose before the history snapshot: previews must never enter undo.
    apply(track, at(track, Number(time.value)));
    closeMode();
    try {
      historyAPI.perform('MUPI: deslocar posição X', () => {
        track.frames = track.frames.map(frame => ({ ...frame, x: frame.x + amount }));
        refresh();
      });
      msg(`MUPI aplicado: ${fmt(amount)} unidades X somadas a todos os quadros. Uma alteração pode ser desfeita.`);
    } catch (error) {
      refresh();
      msg('Não foi possível aplicar o MUPI: ' + (error?.message || 'erro inesperado'));
    }
    updateIdle();
  }

  enterButton.addEventListener('click', enter);
  panel.querySelector('#mupi-cancel').addEventListener('click', () => cancel(true));
  applyButton.addEventListener('click', commit);
  range.addEventListener('input', () => setDelta(range.value));
  number.addEventListener('input', () => setDelta(number.value));
  numberToggle.addEventListener('click', () => {
    const show = number.hidden;
    number.hidden = !show;
    numberToggle.setAttribute('aria-expanded', String(show));
    numberToggle.textContent = show ? 'Ocultar número' : 'Editar número';
    if (show) { number.value = String(delta); number.focus(); }
  });
  document.addEventListener('ta:selection', () => {
    if (active && selected !== active.track) cancel(false);
    updateIdle();
  });
  document.addEventListener('ta:render', () => { if (active) drawPreview(); else updateIdle(); });

  // Any interaction outside the MUPI controls ends preview first. The original
  // action then continues normally (time, playback, selection, export, open, undo).
  for (const type of ['click', 'pointerdown', 'mousedown', 'input', 'change', 'keydown']) {
    document.addEventListener(type, event => {
      if (!active || isPanelTarget(event.target)) return;
      cancel(false);
    }, true);
  }
  window.addEventListener('blur', () => cancel(false));
  updateIdle();
})();
