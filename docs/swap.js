// Sims 4 Language Swap - core logic. Works in the browser and in Node.
// Reads string tables from the player's own game files and builds one mod file.
(function (root) {
  const STBL_TYPE = 0x220557DA;
  const NAME_RE = /^Strings_([A-Z]{3}_[A-Z]{2})\.package$/;
  const LANG_MASK = 0xFF00000000000000n;

  function readPackage(buf) {
    const dv = new DataView(buf);
    const magic = String.fromCharCode(dv.getUint8(0), dv.getUint8(1), dv.getUint8(2), dv.getUint8(3));
    if (magic !== "DBPF") throw new Error("Not a Sims 4 package file.");
    const count = dv.getUint32(36, true);
    let indexOff = dv.getUint32(64, true);
    if (indexOff === 0) indexOff = dv.getUint32(40, true);
    let pos = indexOff;
    const flags = dv.getUint32(pos, true);
    pos += 4;
    const constant = {};
    [[0, "type"], [1, "group"], [2, "instHi"]].forEach(([bit, name]) => {
      if (flags & (1 << bit)) {
        constant[name] = dv.getUint32(pos, true);
        pos += 4;
      }
    });
    const out = [];
    for (let i = 0; i < count; i++) {
      const v = {};
      ["type", "group", "instHi"].forEach((name) => {
        if (name in constant) {
          v[name] = constant[name];
        } else {
          v[name] = dv.getUint32(pos, true);
          pos += 4;
        }
      });
      const instLo = dv.getUint32(pos, true);
      const offset = dv.getUint32(pos + 4, true);
      const size = dv.getUint32(pos + 8, true) & 0x7FFFFFFF;
      const memSize = dv.getUint32(pos + 12, true);
      const comp = dv.getUint16(pos + 16, true);
      pos += 20;
      const inst = (BigInt(v.instHi) << 32n) | BigInt(instLo);
      out.push({
        type: v.type, group: v.group, inst: inst,
        raw: new Uint8Array(buf.slice(offset, offset + size)),
        memSize: memSize, comp: comp,
      });
    }
    return out;
  }

  function writePackage(resources) {
    let bodySize = 96;
    resources.forEach((r) => { bodySize += r.raw.length; });
    const indexSize = 4 + resources.length * 32;
    const out = new Uint8Array(bodySize + indexSize);
    const dv = new DataView(out.buffer);
    out.set([0x44, 0x42, 0x50, 0x46], 0); // DBPF
    dv.setUint32(4, 2, true);
    dv.setUint32(8, 1, true);
    dv.setUint32(36, resources.length, true);
    dv.setUint32(44, indexSize, true);
    dv.setUint32(60, 3, true);
    dv.setUint32(64, bodySize, true);
    let dataPos = 96;
    let ip = bodySize + 4; // index flags stay 0
    resources.forEach((r) => {
      out.set(r.raw, dataPos);
      dv.setUint32(ip, r.type, true);
      dv.setUint32(ip + 4, r.group, true);
      dv.setUint32(ip + 8, Number(r.inst >> 32n), true);
      dv.setUint32(ip + 12, Number(r.inst & 0xFFFFFFFFn), true);
      dv.setUint32(ip + 16, dataPos, true);
      dv.setUint32(ip + 20, (r.raw.length | 0x80000000) >>> 0, true);
      dv.setUint32(ip + 24, r.memSize, true);
      dv.setUint16(ip + 28, r.comp, true);
      dv.setUint16(ip + 30, 1, true);
      dataPos += r.raw.length;
      ip += 32;
    });
    return out;
  }

  // files: [{path, file}] -> Map(lang -> [{path, file}]), base game first.
  function findLanguages(files) {
    const found = new Map();
    files.forEach((f) => {
      const name = f.path.split("/").pop();
      const m = NAME_RE.exec(name);
      if (m) {
        if (!found.has(m[1])) found.set(m[1], []);
        found.get(m[1]).push(f);
      }
    });
    found.forEach((list) => {
      const key = (f) => [f.path.indexOf("/Delta/") !== -1 ? 1 : 0, f.path];
      list.sort((a, b) => {
        const ka = key(a), kb = key(b);
        if (ka[0] !== kb[0]) return ka[0] - kb[0];
        return ka[1] < kb[1] ? -1 : ka[1] > kb[1] ? 1 : 0;
      });
    });
    return found;
  }

  async function languageByte(list) {
    for (const f of list) {
      const entries = readPackage(await f.file.arrayBuffer());
      for (const e of entries) {
        if (e.type === STBL_TYPE) return e.inst >> 56n;
      }
    }
    return null;
  }

  // Returns {bytes, count}
  async function buildMod(langs, src, dst, log) {
    log = log || function () {};
    if (!langs.has(src) || !langs.has(dst)) throw new Error("Language not found in your game files.");
    if (src === dst) throw new Error("Pick two different languages.");
    const srcByte = await languageByte(langs.get(src));
    const dstByte = await languageByte(langs.get(dst));
    if (srcByte === null || dstByte === null) throw new Error("Could not read language codes.");
    const result = new Map();
    const list = langs.get(src);
    for (let i = 0; i < list.length; i++) {
      log("Reading " + (i + 1) + " of " + list.length + "...");
      const entries = readPackage(await list[i].file.arrayBuffer());
      entries.forEach((e) => {
        if (e.type === STBL_TYPE && (e.inst >> 56n) === srcByte) {
          const inst = (e.inst & ~LANG_MASK) | (dstByte << 56n);
          result.set(e.type + ":" + e.group + ":" + inst,
            { type: e.type, group: e.group, inst: inst, raw: e.raw, memSize: e.memSize, comp: e.comp });
        }
      });
    }
    const resources = Array.from(result.values());
    return { bytes: writePackage(resources), count: resources.length };
  }

  const api = { readPackage, writePackage, findLanguages, buildMod };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.SwapCore = api;
})(typeof window !== "undefined" ? window : globalThis);
