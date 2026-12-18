'use strict';
// UI glue only: preview is transient; explicit Apply is recorded by editor history.
(() => {
  const panel = document.querySelector('#gravity-panel');
  if (!panel) return;
  const $g = (selector) => panel.querySelector(selector);
  const gravityRange = $g('#gravity-value'), gravityOut = $g('#gravity-readout');
  const groundRange = $g('#ground-value'), groundOut = $g('#ground-readout');
  const massRange = $g('#mass-value'), massInput = $g('#mass-number'), massUnit = $g('#mass-unit');
  const material = $g('#gravity-material'), customBounce = $g('#gravity-restitution');
  const status = $g('#gravity-status');
  const factor = { mg: 1e-6, g: 1e-3, kg: 1 };
  let preview = null, previewTrack = null, previewResult = null, previewSnapshot = null;
  const fmt = (n, digits=2) => String(Number(Number(n).toFixed(digits))).replace('.', ',');
  let massKgValue = 1;
  const massKg = () => massKgValue;
  function setMassFromKg(kg) {
    massKgValue = Math.max(1e-6, Math.min(1000, Number(kg)));
    const value = massKgValue / factor[massUnit.value];
    massInput.min = String(1e-6 / factor[massUnit.value]); massInput.max = String(1000 / factor[massUnit.value]);
    massInput.value = String(Number(value.toFixed(6)));
    massRange.value = String(Math.round(Math.log10(massKgValue / 1e-6) / 9 * 1000));
    $g('#mass-readout').value = fmt(value, 6) + ' ' + massUnit.value;
    $g('#mass-readout').textContent = $g('#mass-readout').value;
  }
  function setGroundBounds() {
    if (!svg) return;
    const vb = svg.viewBox?.baseVal;
    const low = vb?.y ?? 0, high = low + (vb?.height || 350);
    groundRange.min = String(Math.max(-10000, low)); groundRange.max = String(Math.min(10000, high));
    groundRange.value = String(Math.max(Number(groundRange.min), Math.min(Number(groundRange.max), high)));
    groundOut.value = fmt(groundRange.value, 1); groundOut.textContent = groundOut.value;
  }
  function clearPreview(message, redraw = true) {
    preview = null; previewTrack = null; previewResult = null; previewSnapshot = null;
    $g('#gravity-apply').disabled = true;
    if (message) status.textContent = message;
    if (redraw && typeof refresh === 'function') refresh();
  }
  function readGeometry(track) {
    const box = track.element.getBBox();
    if (!Number.isFinite(box.height) || box.height <= 0) throw Error('Não consegui medir a altura do objeto selecionado; escolha uma forma com área mensurável.');
    const pose = at(track, 0);
    const radius = Math.max(0, box.height * pose.scale * pose.scaleY / 20000);
    const centerOffset = track.cy + (box.y + box.height / 2 - track.cy) * pose.scale * pose.scaleY / 10000;
    return { radius, centerOffset };
  }
  function simulatePreview() {
    if (!selected) { status.textContent = 'Selecione um objeto primeiro. A simulação nunca escolhe objetos automaticamente.'; return; }
    try {
      stop();
      const geometry = readGeometry(selected);
      const sampler = (t) => at(selected, t);
      const simFrames = selected.frames.map(frame => ({ ...frame, y: frame.y + geometry.centerOffset }));
      const options = {
        frames: simFrames, samplePose: t => ({ ...sampler(t), y: sampler(t).y + geometry.centerOffset }),
        duration: Number(duration.value), fps: Number($g('#gravity-fps').value),
        gravity: Number(gravityRange.value), groundY: Number(groundRange.value), radius: geometry.radius,
        mass: massKg(), material: material.value,
        ...(material.value === 'custom' ? { restitution: Number(customBounce.value) } : {})
      };
      previewResult = TraceAnimatorGravity.simulate(options);
      preview = { result: previewResult, centerOffset: geometry.centerOffset };
      previewTrack = selected;
      previewSnapshot = JSON.stringify(selected.frames);
      $g('#gravity-apply').disabled = false;
      const lastImpact = previewResult.frames.reduce((best, frame) => Math.max(best, frame.impactVelocity), 0);
      status.textContent = `Prévia pronta: ${previewResult.frames.length} amostras; ${lastImpact > 0 ? 'houve impacto' : 'sem impacto durante a duração'}. Somente o objeto selecionado colide com o chão horizontal.`;
      refresh();
    } catch (error) { clearPreview('Simulação não aplicada: ' + error.message); }
  }
  function poseAtPreview(t) {
    if (!preview || !previewTrack || previewTrack !== selected) return null;
    const frames = preview.result.frames;
    if (t <= frames[0].t) return frames[0];
    if (t >= frames.at(-1).t) return frames.at(-1);
    let i = 1; while (frames[i].t < t) i++;
    const a = frames[i - 1], b = frames[i], p = (t - a.t) / (b.t - a.t), out = {};
    for (const key of ['y','scaleX','scaleY']) out[key] = a[key] + (b[key] - a[key]) * p;
    return out;
  }
  function renderPreview() {
    if (!preview || !selected || selected !== previewTrack) return;
    // A preview is a read-only overlay. Never let it repaint a track after an
    // edit made through properties, the timeline, a gesture, or another tool.
    if (previewSnapshot !== JSON.stringify(previewTrack.frames)) {
      clearPreview('A animação mudou; prévia descartada. Gere outra antes de aplicar.', false);
      return;
    }
    const p = poseAtPreview(Number(time.value));
    if (!p) return;
    const base = at(selected, Number(time.value));
    apply(selected, { ...base, y: p.y - preview.centerOffset, scaleX: p.scaleX, scaleY: p.scaleY });
  }
  gravityRange.addEventListener('input', () => { gravityOut.value = fmt(gravityRange.value, 0); gravityOut.textContent = gravityOut.value; });
  groundRange.addEventListener('input', () => { groundOut.value = fmt(groundRange.value, 1); groundOut.textContent = groundOut.value; });
  massRange.addEventListener('input', () => {
    const kg = 1e-6 * 10 ** (Number(massRange.value) / 1000 * 9);
    setMassFromKg(kg);
  });
  massInput.addEventListener('change', () => {
    const n = Number(massInput.value);
    if (!Number.isFinite(n) || n <= 0) { setMassFromKg(1); return; }
    setMassFromKg(n * factor[massUnit.value]);
  });
  const fpsRange = $g('#gravity-fps'), fpsOut = $g('#gravity-fps-readout');
  fpsRange.addEventListener('input', () => { fpsOut.value = fpsRange.value; fpsOut.textContent = fpsOut.value; });
  customBounce.addEventListener('input', () => {
    const out = panel.querySelector('[for="gravity-restitution"]');
    out.value = fmt(customBounce.value, 2); out.textContent = out.value;
  });
  massUnit.addEventListener('change', () => setMassFromKg(massKg()));
  $g('#mass-edit-toggle').addEventListener('click', () => {
    massInput.hidden = !massInput.hidden;
    $g('#mass-edit-toggle').textContent = massInput.hidden ? 'Digitar valor' : 'Ocultar valor';
    if (!massInput.hidden) massInput.focus();
  });
  panel.querySelectorAll('[data-mass-kg]').forEach(button => button.addEventListener('click', () => setMassFromKg(Number(button.dataset.massKg))));
  material.addEventListener('change', () => { $g('#custom-bounce-row').hidden = material.value !== 'custom'; });
  for (const input of [gravityRange, groundRange, massRange, massInput, fpsRange, customBounce, material, duration]) {
    input.addEventListener('input', () => { if (preview) clearPreview('Parâmetros alterados; gere a prévia novamente.'); });
    input.addEventListener('change', () => { if (preview) clearPreview('Parâmetros alterados; gere a prévia novamente.'); });
  }
  $g('#gravity-preview').addEventListener('click', simulatePreview);
  $g('#gravity-clear').addEventListener('click', () => clearPreview('Prévia limpa; nenhum quadro foi alterado.'));
  $g('#gravity-apply').addEventListener('click', () => {
    if (!preview || !selected || selected !== previewTrack) { status.textContent = 'Gere uma prévia do objeto selecionado antes de aplicar.'; return; }
    try {
      if (previewSnapshot !== JSON.stringify(selected.frames)) throw Error('A trilha mudou desde a prévia; gere uma nova simulação.');
      const plan = TraceAnimatorGravity.createBakePlan(selected, preview.result, { samplePose: t => at(selected, t), centerOffset: preview.centerOffset });
      if (plan.afterFrames.some(f => f.scaleX < 10 || f.scaleX > 300 || f.scaleY < 10 || f.scaleY > 300)) throw Error('A deformação excede o intervalo permitido de 10–300%. Ajuste os parâmetros ou a cena.');
      historyAPI.performUndoable('Aplicar simulação física', () => {
        if (!plan.apply()) throw Error('A trilha mudou desde a prévia; gere uma nova simulação.');
      });
      preview = null; previewTrack = null; previewResult = null; previewSnapshot = null;
      $g('#gravity-apply').disabled = true;
      refresh();
      status.textContent = `Simulação aplicada e registrada no histórico. ${selected.frames.length} quadros, incluindo os tempos originais; use Desfazer para reverter.`;
      msg('Simulação física aplicada; use Desfazer para restaurar os quadros anteriores.');
    } catch (error) { status.textContent = 'Não foi possível aplicar: ' + error.message; }
  });
  document.addEventListener('ta:selection', () => {
    if (preview) { preview = null; previewTrack = null; previewResult = null; }
    $g('#gravity-apply').disabled = true;
    setGroundBounds();
    if (typeof refresh === 'function') refresh();
  });
  document.addEventListener('ta:render', renderPreview);
  // Property inputs are intentionally live previews, not saved keyframes. Drop
  // the physics overlay without refreshing so the just-edited pose stays visible.
  document.addEventListener('input', event => {
    if (preview && event.target?.matches?.('[data-prop]')) {
      clearPreview('Propriedade editada; prévia descartada. Gere novamente para aplicar a simulação.', false);
    }
  });
  // All committed editor actions invalidate a bake made from an older track.
  document.addEventListener('ta:history-change', () => {
    if (preview) clearPreview('A animação mudou; prévia descartada. Gere outra antes de aplicar.', true);
  });
  document.querySelector('#file').addEventListener('change', () => setTimeout(setGroundBounds, 0));
  document.querySelector('#project-file').addEventListener('change', () => setTimeout(setGroundBounds, 0));
  setGroundBounds();
  setMassFromKg(1);
  $g('#custom-bounce-row').hidden = true;
  $g('#gravity-apply').disabled = true;
})();
