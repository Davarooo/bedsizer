// Build-time bridge: reads drawing specs (JSON) on stdin, prints the SVGs as JSON.
// Python calls this once per build so static pages use the exact browser drawing code.
const draw = require('../static/draw.js');

let raw = '';
process.stdin.on('data', (c) => { raw += c; });
process.stdin.on('end', () => {
  const specs = JSON.parse(raw);
  const out = {};
  for (const [key, s] of Object.entries(specs)) {
    if (s.kind === 'room') out[key] = draw.room(s);
    else if (s.kind === 'pair') out[key] = draw.pair(s.a, s.b, s.size);
    else if (s.kind === 'single') out[key] = draw.single(s.bed, s.scale, s.selected);
    else if (s.kind === 'pillows') out[key] = draw.pillowBed(s.bed, s.pillow, s.n, s.scale);
    else if (s.kind === 'headboard') out[key] = draw.headboard(s.bed, s.hb, s.scale);
    else if (s.kind === 'bunk') out[key] = draw.bunk(s.spec, s.scale);
    else if (s.kind === 'murphy') out[key] = draw.murphy(s.spec, s.scale);
    else if (s.kind === 'bedside') out[key] = draw.bedSide(s.spec, s.scale);
    else throw new Error('unknown drawing kind: ' + s.kind);
  }
  process.stdout.write(JSON.stringify(out));
});
