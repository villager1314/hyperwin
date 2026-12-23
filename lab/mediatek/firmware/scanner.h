#pragma once
// Loaded PE32+ image. Only use section padding within the final occupied page.
static W lo, hi, CODE, BOX, ks, ksend, ex, countEx, ro, roend;
static int layout(U *p) {
  if (!p || ((Q)p & 4095) || p[0] != 'M' || p[1] != 'Z')
    return 2;
  W pe = word(p + 60);
  if (pe < 64 || pe > 1024)
    return 2;
  U *h = p + pe;
  W size = word(h + 80), n = h[6] + 256u * h[7],
    off = 24 + h[20] + 256u * h[21];
  if (word(h) != 0x4550 || h[4] != 0x64 || h[5] != 0xaa ||
      (word(h + 24) & 65535) != 0x20b || word(h + 56) != 4096 || size < 4096 ||
      size > 0x4000000 || (size & 4095) || off < 168 || word(h + 132) < 4 ||
      n > 96 || pe + off + 40 * n > 4096)
    return 2;
  ex = word(h + 160);
  W len = word(h + 164);
  if (!ex || (ex & 3) || !len || (len & 7) || ex >= size || len > size - ex)
    return 10;
  countEx = len / 8;
  W end = 4096, flags = 0;
  ks = ksend = 0;
  for (W i = 0; i < n; i++) {
    U *s = h + off + 40 * i;
    W va = word(s + 12), v = word(s + 8), raw = word(s + 16), fl = word(s + 36);
    W span = v > raw ? v : raw;
    if (va < end || (va & 4095) || va >= size || span > size - va)
      return 3;
    end = (va + span + 4095) & ~4095u;
    Q name = addr(s);
    if (name == 0x747865742eULL) {
      if ((flags & 1) || fl != 0x68000020 || v < 512 || (v & 3))
        return 3;
      lo = va;
      hi = va + v;
      CODE = (va + span + 63) & ~63u;
      if (CODE + sizeof(relay) > end || hi <= end - 4096)
        return 5;
      flags |= 1;
    } else if (name == 0x617461642eULL) {
      if ((flags & 2) || fl != 0xc8000040)
        return 3;
      BOX = (va + span + 127) & ~127u;
      if (BOX + 896 > end || va + v <= end - 4096)
        return 6;
      flags |= 2;
    } else if (name == 0x5043534bULL && fl == 0x68000020) {
      ks = va;
      ksend = va + v;
    } else if (name == 0x61746164702eULL && ex >= va && ex + len <= va + v &&
               (fl & 0xe0000000) == 0x40000000) {
      flags |= 4;
    } else if (name == 0x61746164722eULL && (fl & 0xe0000000) == 0x40000000) {
      ro = va;
      roend = va + v;
      flags |= 8;
    }
  }
  if (flags != 15 || BOX <= CODE)
    return 3;
  return 0;
}
// Require a single enclosing ARM64 unwind record. Chained records are
// unsupported.
static int covered(U *p, W first, W last) {
  W a = 0, b = countEx;
  while (a < b) {
    W m = a + (b - a) / 2;
    if (word(p + ex + 8 * m) <= first)
      a = m + 1;
    else
      b = m;
  }
  if (!a)
    return 0;
  U *r = p + ex + 8 * (a - 1);
  W start = word(r), u = word(r + 4), length;
  if (start < lo || start >= hi || (start & 3) || start > first || last < first)
    return 0;
  if ((u & 3) == 0) {
    if (u < ro || u + 4 < u || u + 4 > roend)
      return 0;
    W hdr = word(p + u);
    if (hdr & 0xc0000)
      return 0;
    length = (hdr & 0x3ffff) * 4;
  } else if ((u & 3) == 1 || (u & 3) == 2)
    length = ((u >> 2) & 2047) * 4;
  else
    return 0;
  return length <= hi - start && last < start + length &&
         (a == countEx || word(r + 8) >= start + length);
}
static W branch(W from, W to) {
  return 0x14000000u | (((to - from) >> 2) & 0x3ffffff);
}
static W target(W at, W ins) {
  W off = (ins & 0x3ffffff) << 2;
  if (off & 0x8000000)
    off |= 0xf0000000;
  return at + off;
}
static W unique(U *p, const W *pattern, W count) {
  W found = 0;
  for (W i = lo; i <= hi - count * 4; i += 4) {
    if (word(p + i) != pattern[0])
      continue;
    W j = 1;
    while (j < count && word(p + i + 4 * j) == pattern[j])
      ++j;
    if (j == count) {
      if (found)
        return 0;
      found = i;
    }
  }
  return found;
}
#define FIND(pattern) unique(p, pattern, sizeof(pattern) / 4)
static W call_variant;
