#pragma once
// ACPI discovery and per-sender interrupt target rows.
static int valid(const U *p, W l) {
  W sum = 0;
  for (W i = 0; i < l; i++)
    sum += p[i];
  return !(sum & 255);
}
static Q ids[8];
static W cores;
// Build each sender's target lists once. Use only RSS-independent Aff0 values.
static void make_rows(U *base) {
  for (W a = 0; a < 8; a++) {
    Q *row = (Q *)(base + 80 * a);
    row[0] = a < cores ? ids[a] : ~0ull;
    if (a >= cores)
      continue;
    W used = 0;
    for (W b = 0; b < cores; b++) {
      if (a == b)
        continue;
      Q x = ids[b], key = ((x & 0xff00) << 8) | ((x & 0xff0000) << 16) |
                          ((x & 0xff00000000ull) << 16);
      W k = 1;
      while (k <= used && (row[k] & ~65535ull) != key)
        ++k;
      if (k > used)
        row[++used] = key;
      row[k] |= 1ull << (x & 15);
    }
  }
}
static int topology(const U *sys) {
  const U *tab = (void *)addr(sys + 112), *r = 0;
  Q n = addr(sys + 104);
  if (!tab || n > 256)
    return 0;
  for (Q i = 0; i < n; i++, tab += 24)
    if (addr(tab) == 0x11d3e4f18868e871ULL &&
        addr(tab + 8) == 0x81883cc7800022bcULL) {
      r = (void *)addr(tab + 16);
      break;
    }
  if (!r || addr(r) != 0x2052545020445352ULL || r[15] < 2 ||
      word(r + 20) != 36 || !valid(r, 20) || !valid(r, 36))
    return 0;
  const U *x = (void *)addr(r + 24);
  if (!x || word(x) != 0x54445358)
    return 0;
  W l = word(x + 4);
  if (l < 36 || l > 2084 || (l - 36) % 8 || !valid(x, l))
    return 0;
  W f = 0, m = 0;
  cores = 0;
  for (W i = 36; i < l; i += 8) {
    const U *p = (void *)addr(x + i);
    if (!p)
      return 0;
    W sig = word(p), sz = word(p + 4);
    if (sig == 0x50434146) {
      if (++f > 1 || sz < 131 || sz > 4096 || p[129] != 3 || !valid(p, sz))
        return 0;
    }
    if (sig != 0x43495041)
      continue;
    if (++m > 1 || sz < 44 || sz > 131072 || !valid(p, sz))
      return 0;
    for (W j = 44; j < sz;) {
      const U *q = p + j;
      if (sz - j < 2 || q[1] < 2 || q[1] > sz - j)
        return 0;
      if (*q == 11) {
        if (q[1] < 76)
          return 0;
        if (!(word(q + 12) & 1)) {
          j += q[1];
          continue;
        }
        Q id = addr(q + 68) & 0xff00ffffffULL;
        if (cores >= 8 || (id & 0xf0))
          return 0;
        W k = cores;
        while (k && ids[k - 1] > id) {
          ids[k] = ids[k - 1];
          k--;
        }
        if (k && ids[k - 1] == id)
          return 0;
        ids[k] = id;
        cores++;
      }
      j += q[1];
    }
  }
  return m && f && cores >= 2 && ids[0] == 0;
}
