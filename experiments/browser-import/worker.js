import { loadPyodide } from 'https://cdn.jsdelivr.net/pyodide/v0.29.4/full/pyodide.mjs';

const sourceFiles = [
  '__init__.py',
  'abilities.json',
  'abilities.py',
  'catalog.py',
  'store.py',
  'maps/__init__.py',
  'maps/versions.py',
  'importer/__init__.py',
  'importer/build.py',
  'importer/casts.py',
  'importer/feed.py',
  'importer/rounds.py',
];

async function download(url, { credentials = 'same-origin' } = {}) {
  const response = await fetch(url, { credentials });
  if (!response.ok) throw new Error(`Download failed (HTTP ${response.status}) for ${new URL(url).pathname}.`);
  return new Uint8Array(await response.arrayBuffer());
}

function write(pyodide, path, bytes) {
  pyodide.FS.mkdirTree(path.slice(0, path.lastIndexOf('/')));
  pyodide.FS.writeFile(path, bytes);
}

async function start() {
  const pyodide = await loadPyodide({ indexURL: 'https://cdn.jsdelivr.net/pyodide/v0.29.4/full/' });
  await pyodide.loadPackage(['orjson', 'zstandard']);
  await Promise.all(sourceFiles.map(async (file) => {
    const url = new URL(`../../src/cloudvision/${file}`, import.meta.url);
    write(pyodide, `/experiment/cloudvision/${file}`, await download(url));
  }));
  const harness = new URL('./benchmark.py', import.meta.url);
  write(pyodide, '/experiment/benchmark.py', await download(harness));
  pyodide.runPython(`
import json, shutil, sys
from pathlib import Path
sys.path.insert(0, "/experiment")
import benchmark
  `);
  return pyodide;
}

let runtime;
self.onmessage = async ({ data: mapId }) => {
  try {
    const cold = !runtime;
    const pyodide = await (runtime ??= start());
    if (cold) self.postMessage({ phase: 'ready' });

    pyodide.globals.set('map_id', mapId);
    const files = JSON.parse(pyodide.runPython('json.dumps(benchmark.files_for(map_id))'));
    const grid = pyodide.runPython('benchmark.GRID_ROOT');
    self.postMessage({ phase: 'download' });
    const began = performance.now();
    const sizes = await Promise.all(files.map(async (file) => {
      const bytes = await download(new URL(`${grid}/${file}`), { credentials: 'omit' });
      write(pyodide, `/grid/${file}`, bytes);
      return bytes.length;
    }));
    const downloadMs = Math.round(performance.now() - began);

    self.postMessage({ phase: 'import' });
    const result = JSON.parse(pyodide.runPython(`
try:
    result = benchmark.measure(map_id, Path("/grid"), Path("/result"))
finally:
    shutil.rmtree("/grid")
    shutil.rmtree("/result", ignore_errors=True)
json.dumps(result)
    `));
    // The pinned runtime exposes its WebAssembly heap here. This excludes JS and browser overhead.
    const wasmBytes = pyodide._module.HEAPU8.buffer.byteLength;
    self.postMessage({ phase: 'done', result: { ...result, downloadMs, gridBytes: sizes.reduce((sum, size) => sum + size, 0), wasmBytes } });
  } catch (error) {
    self.postMessage({ phase: 'error', message: error.message });
  }
};
