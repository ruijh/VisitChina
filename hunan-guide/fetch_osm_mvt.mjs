// Minimal dependency-free Mapbox Vector Tile decoder for Hunan OSM input.
import zlib from 'node:zlib';

function varint(b, o, end) {
  let v = 0, mul = 1, byte;
  do {
    if (o.p >= end) throw new Error('varint exceeds tile data');
    byte = b[o.p++];
    v += (byte & 0x7f) * mul;
    if (mul > Number.MAX_SAFE_INTEGER / 128) throw new Error('varint too large');
    mul *= 128;
  } while (byte & 0x80);
  return v;
}
const zigzag = v => Math.floor(v / 2) * (v % 2 ? -1 : 1) - (v % 2);

function message(b, start, end) {
  const out = [];
  let p = start;
  while (p < end) {
    const o = { p };
    const key = varint(b, o, end);
    p = o.p;
    const fn = Math.floor(key / 8), wt = key % 8;
    if (wt === 0) {
      const v = varint(b, o, end); p = o.p; out.push([fn, wt, v]);
    } else if (wt === 1) {
      if (p + 8 > end) throw new Error('double exceeds tile data');
      out.push([fn, wt, b.readDoubleLE(p)]); p += 8;
    } else if (wt === 2) {
      const len = varint(b, o, end); p = o.p;
      if (p + len > end) throw new Error('field exceeds tile data');
      out.push([fn, wt, b.subarray(p, p + len)]); p += len;
    } else if (wt === 5) {
      if (p + 4 > end) throw new Error('float exceeds tile data');
      out.push([fn, wt, b.readFloatLE(p)]); p += 4;
    } else throw new Error('unsupported wire type ' + wt);
  }
  return out;
}

function value(fields) {
  for (const [fn, , v] of fields) {
    if (fn === 1) return v.toString('utf8');
    if (fn >= 2 && fn <= 5) return Number(v);
    if (fn === 6) return zigzag(Number(v));
    if (fn === 7) return !!v;
  }
  return null;
}

function geometry(g) {
  const o = { p: 0 }, out = [];
  let cur, x = 0, y = 0, countCommands = 0;
  while (o.p < g.length) {
    const cmd = varint(g, o, g.length), id = cmd & 7, count = Math.floor(cmd / 8);
    if (count > 100000 || ++countCommands > 2000000) throw new Error('invalid geometry commands');
    if (id === 1) {
      for (let k = 0; k < count; k++) {
        x += zigzag(varint(g, o, g.length)); y += zigzag(varint(g, o, g.length));
        cur = [[x, y]]; out.push(cur);
      }
    } else if (id === 2) {
      for (let k = 0; k < count; k++) {
        x += zigzag(varint(g, o, g.length)); y += zigzag(varint(g, o, g.length));
        if (!cur) throw new Error('LineTo without MoveTo');
        cur.push([x, y]);
      }
    } else if (id === 7) {
      if (!cur) throw new Error('ClosePath without MoveTo');
      cur.push([cur[0][0], cur[0][1]]);
    } else throw new Error('unknown geometry command ' + id);
  }
  return out;
}

export function decodeTile(input) {
  let b = input;
  if (b[0] === 0x1f && b[1] === 0x8b) b = zlib.gunzipSync(b, { maxOutputLength: 64 * 1024 * 1024 });
  if (b[0] !== 0x1a) throw new Error('response is not a vector tile');
  const layers = [];
  for (const [fn, wt, v] of message(b, 0, b.length)) {
    if (fn !== 3 || wt !== 2) continue;
    const layer = { name: '', extent: 4096, features: [] };
    const keys = [], values = [];
    for (const [f, w, v2] of message(v, 0, v.length)) {
      if (f === 1 && w === 2) layer.name = v2.toString('utf8');
      else if (f === 2 && w === 2) layer.features.push(v2);
      else if (f === 3 && w === 2) keys.push(v2.toString('utf8'));
      else if (f === 4 && w === 2) values.push(value(message(v2, 0, v2.length)));
      else if (f === 5 && w === 0) layer.extent = Number(v2);
    }
    const raw = layer.features;
    layer.features = [];
    for (const fb of raw) {
      const tags = [];
      let type = 0, geom;
      for (const [f, w, v2] of message(fb, 0, fb.length)) {
        if (f === 2 && w === 2) {
          const o = { p: 0 };
          while (o.p < v2.length) tags.push(varint(v2, o, v2.length));
        } else if (f === 3 && w === 0) type = Number(v2);
        else if (f === 4 && w === 2) geom = v2;
      }
      const props = {};
      for (let k = 0; k + 1 < tags.length; k += 2) props[keys[tags[k]]] = values[tags[k + 1]];
      layer.features.push({ type, props, geom: geom ? geometry(geom) : [] });
    }
    layers.push(layer);
  }
  return layers;
}
