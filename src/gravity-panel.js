'use strict';
// Navigation only: simulation, keyframes, history and value controls stay in gravity-ui.js.
(() => {
  const panel = document.getElementById('gravity-panel');
  const opener = document.getElementById('gravity-open');
  const back = document.getElementById('gravity-back');
  const aside = document.querySelector('main > aside.panel');
  const propertyControls = aside?.querySelector('.property-controls');
  if (!panel || !opener || !back || !aside || !propertyControls) return;

  // Make physics a sibling destination in the inspector, not another transform control.
  aside.append(panel);
  opener.setAttribute('aria-controls', panel.id);
  let inertBeforeOpen = [];

  function syncObjectContext() {
    const heading = document.getElementById('selection')?.textContent?.trim();
    const context = document.getElementById('gravity-object-context');
    if (!context) return;
    context.textContent = heading && heading !== 'Nenhuma forma selecionada'
      ? `Objeto atual: ${heading}. A gravidade não escolhe formas automaticamente.`
      : 'Nenhum objeto selecionado. Escolha uma forma no palco antes de pré-visualizar.';
  }

  function setOpen(open, restoreFocus = true) {
    if (open) {
      const mupi = aside.querySelector('#mupi-editor');
      if (mupi && !mupi.hidden) {
        const message = document.getElementById('ta-property-message');
        if (message) message.textContent = 'Aplique ou cancele a edição MUPI antes de abrir a física.';
        return;
      }
      syncObjectContext();
      inertBeforeOpen = [...aside.children].filter(node => node !== panel).map(node => [node, node.inert]);
      inertBeforeOpen.forEach(([node]) => { node.inert = true; });
      panel.hidden = false;
      document.body.classList.add('ta-gravity-open');
      opener.setAttribute('aria-expanded', 'true');
      back.focus({ preventScroll: true });
      return;
    }
    document.body.classList.remove('ta-gravity-open');
    panel.hidden = true;
    opener.setAttribute('aria-expanded', 'false');
    inertBeforeOpen.forEach(([node, wasInert]) => { node.inert = wasInert; });
    inertBeforeOpen = [];
    if (restoreFocus) opener.focus({ preventScroll: true });
  }

  opener.addEventListener('click', () => setOpen(!document.body.classList.contains('ta-gravity-open'), false));
  back.addEventListener('click', () => setOpen(false));
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && document.body.classList.contains('ta-gravity-open')) {
      event.preventDefault();
      setOpen(false);
    }
  });
  const playback = document.getElementById('gravity-play');
  const scrubber = document.getElementById('gravity-time');
  const timeLabel = document.getElementById('gravity-time-label');
  function syncTransport() {
    scrubber.max = duration.value;
    scrubber.value = time.value;
    timeLabel.textContent = Number(time.value).toFixed(1).replace('.', ',') + ' s';
    playback.textContent = playing ? '❚❚ Pausar' : '▶ Reproduzir';
  }
  playback.addEventListener('click', () => { document.getElementById('play').click(); syncTransport(); });
  scrubber.addEventListener('input', () => { time.value = scrubber.value; time.dispatchEvent(new Event('input', {bubbles:true})); syncTransport(); });
  document.addEventListener('ta:render', syncTransport);
  document.addEventListener('ta:selection', syncObjectContext);
  syncTransport();
  syncObjectContext();
})();
