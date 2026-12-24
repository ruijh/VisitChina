// 极简 Mapbox Vector Tile（protobuf）解码器：只依赖 Node 内置模块
// 所有读取都带越界检查：没有这道保护时，损坏或非瓦片的响应会被当成几何指令无限解码直到内存耗尽

function varint(b, o, end) {
  let v = 0, mul = 1, byte;
  do {
    if (o.p >= end) throw new Error('varint 越界');
    byte = b[o.p++];
    v += (byte & 0x7f) * mul;
    mul *= 128;
  } while (byte & 0x80);
  return v;
}

function zigzag(v) {
  const h = Math.floor(v / 2);
  return v % 2 ? -h - 1 : h;
}

// 解析一段 protobuf 消息，返回 [fieldNo, wireType, value][]
// wireType 0/1/5 为数值，2 为 Buffer 子段
function message(b, start, end) {
  const out = [];
  let p = start;
  while (p < end) {
    const o = { p };
    const key = varint(b, o, end);
    p = o.p;
    const fn = Math.floor(key / 8), wt = key % 8;
    if (wt === 0) {
      const v = varint(b, o, end);
      p = o.p;
      out.push([fn, 0, v]);
    } else if (wt === 1) {
      if (p + 8 > end) throw new Error('double 越界');
      out.push([fn, 1, b.readDoubleLE(p)]);
      p += 8;
    } else if (wt === 2) {
      const len = varint(b, o, end);
      p = o.p;
      if (p + len > end) throw new Error('length 越界');
      out.push([fn, 2, b.subarray(p, p + len)]);
      p += len;
    } else if (wt === 5) {
      if (p + 4 > end) throw new Error('float 越界');
      out.push([fn, 5, b.readFloatLE(p)]);
      p += 4;
    } else {
      throw new Error('不支持的 wire type ' + wt);
    }
  }
  return out;
}

function decodeValue(fields) {
  for (const [fn, , v] of fields) {
    if (fn === 1) return v.toString('utf8');
    if (fn === 2) return v;
    if (fn === 3) return v;
    if (fn === 4) return Number(v);
    if (fn === 5) return Number(v);
    if (fn === 6) return zigzag(Number(v));
    if (fn === 7) return !!v;
  }
  return null;
}

// 几何命令流 -> [[ring/line], ...]，每个 ring/line 为 [x, y] 列表（瓦片局部坐标）
function decodeGeometry(g) {
  const o = { p: 0 };
  const out = [];
  let cur = null, x = 0, y = 0;
  let cmds = 0;
  while (o.p < g.length) {
    const cmd = varint(g, o, g.length);
    const id = cmd & 7, count = Math.floor(cmd / 8);
    if (count > 200000) throw new Error('几何指令异常 ' + cmd);
    if (++cmds > 2e6) throw new Error('几何指令过多');
    if (id === 1) { // MoveTo
      for (let k = 0; k < count; k++) {
        x += zigzag(varint(g, o, g.length));
        y += zigzag(varint(g, o, g.length));
        cur = [[x, y]];
        out.push(cur);
      }
    } else if (id === 2) { // LineTo
      for (let k = 0; k < count; k++) {
        x += zigzag(varint(g, o, g.length));
        y += zigzag(varint(g, o, g.length));
        if (!cur) throw new Error('LineTo 之前没有 MoveTo');
        cur.push([x, y]);
      }
    } else if (id === 7) { // ClosePath
      if (!cur) throw new Error('ClosePath 之前没有 MoveTo');
      cur.push([cur[0][0], cur[0][1]]);
    } else {
      throw new Error('未知几何命令 ' + id);
    }
  }
  return out;
}

// 解码一块瓦片：[{ name, extent, features: [{ id, type, props, geom }] }]
// type: 1=Point 2=LineString 3=Polygon
export function decodeTile(buf) {
  let b = buf;
  if (b[0] === 0x1f && b[1] === 0x8b) b = zlibGunzip(b);
  // 矢量瓦片首字节必为 0x1a（Tile.layers 字段），否则多半是网关返回的 HTML 错误页
  if (b[0] !== 0x1a) throw new Error('响应不是矢量瓦片');
  const layers = [];
  for (const [fn, wt, v] of message(b, 0, b.length)) {
    if (fn !== 3 || wt !== 2) continue;
    const layer = { name: '', extent: 4096, features: [] };
    const keys = [];
    const values = [];
    for (const [lfn, lwt, lv] of message(v, 0, v.length)) {
      if (lfn === 1 && lwt === 2) layer.name = lv.toString('utf8');
      else if (lfn === 2 && lwt === 2) layer.features.push(lv);
      else if (lfn === 3 && lwt === 2) keys.push(lv.toString('utf8'));
      else if (lfn === 4 && lwt === 2) values.push(decodeValue(message(lv, 0, lv.length)));
      else if (lfn === 5 && lwt === 0) layer.extent = Number(lv);
    }
    // 原始要素字节段先取出，解码结果写进新数组：边遍历边往同一个数组追加会无限循环
    const raw = layer.features;
    layer.features = [];
    for (const fb of raw) {
      let tags = [];
      let type = 0;
      let geom = null;
      let id = 0;
      for (const [ffn, fwt, fv] of message(fb, 0, fb.length)) {
        if (ffn === 1 && fwt === 0) id = fv;
        else if (ffn === 2 && fwt === 2) {
          const o = { p: 0 };
          while (o.p < fv.length) tags.push(varint(fv, o, fv.length));
        } else if (ffn === 3 && fwt === 0) type = Number(fv);
        else if (ffn === 4 && fwt === 2) geom = fv;
      }
      const props = {};
      for (let k = 0; k + 1 < tags.length; k += 2) props[keys[tags[k]]] = values[tags[k + 1]];
      layer.features.push({ id: String(id), type, props, geom: geom ? decodeGeometry(geom) : [] });
    }
    layers.push(layer);
  }
  return layers;
}

import zlib from 'node:zlib';
function zlibGunzip(b) {
  return zlib.gunzipSync(b, { maxOutputLength: 64 * 1024 * 1024 });
}
