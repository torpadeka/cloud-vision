const form = document.querySelector('form');
const map = document.querySelector('#map');
const start = document.querySelector('#start');
const cancel = document.querySelector('#cancel');
const status = document.querySelector('#status');
const result = document.querySelector('#result');

let worker;
let timer;

function finish(message, reset = false) {
  clearInterval(timer);
  if (reset) {
    worker?.terminate();
    worker = undefined;
  }
  status.textContent = message;
  start.disabled = false;
  cancel.disabled = true;
}

form.addEventListener('submit', (event) => {
  event.preventDefault();
  start.disabled = true;
  cancel.disabled = false;
  result.textContent = '';

  const began = performance.now();
  let startMs = null;
  let previous = began;
  let maxUiGapMs = 0;
  timer = setInterval(() => {
    const now = performance.now();
    maxUiGapMs = Math.max(maxUiGapMs, Math.round(now - previous));
    previous = now;
  }, 50);

  status.textContent = worker ? 'Preparing import…' : 'Starting Python…';
  worker ??= new Worker('./worker.js', { type: 'module' });
  worker.onerror = (error) => finish(error.message || 'The import worker could not start.', true);
  worker.onmessage = ({ data }) => {
    switch (data.phase) {
      case 'ready':
        startMs = Math.round(performance.now() - began);
        break;
      case 'download':
        status.textContent = 'Downloading from Cloud9…';
        break;
      case 'import':
        status.textContent = 'Importing map…';
        break;
      case 'done':
        result.textContent = JSON.stringify({ ...data.result, startMs, maxUiGapMs }, null, 2);
        finish('Import complete');
        break;
      case 'error':
        finish(data.message, true);
        break;
    }
  };
  worker.postMessage(map.value);
});

cancel.addEventListener('click', () => finish('Import cancelled', true));
