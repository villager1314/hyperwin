#define TEST
#include "compat.c"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
int main() {
  U *p = aligned_alloc(4096, 0x124a000);
  assert(p);
  assert(fread(p, 1, 0x124a000, stdin) == 0x124a000);
  cores = 8;
  for (W i = 0; i < cores; i++)
    ids[i] = i;
  assert(layout(p) == 0);
  W t = M[16] = 0x355498, s = M[15] = 0x214994;
  W stub[] = {0xa9bf47f0, word(p + s), 0xd2800030,
              0xd51be330, 0xa8c147f0,  branch(t + 20, 0x214940)};
  __builtin_memcpy(p + t, stub, 24);
  *(W *)(p + s) = branch(s, t);
  *(W *)(p + t + 20) = branch(t + 20, s + 4);
  assert(install(p) == 9 && word(p + CODE) == 0);
  *(W *)(p + t + 20) = stub[5];
  for (unsigned i = 0; i < 7; i++) {
    W off = ((W[]){0, 0x4a6df4, CODE, BOX, 0x4ab008, t + 12, 0x62d808})[i];
    p[off] ^= 1;
    W result = install(p);
    printf("%u=%u\n", i, result);
    assert(result == ((W[]){2, 4, 5, 6, 8, 9, 4})[i]);
    p[off] ^= 1;
  }
  // Bad exception directory and insufficient space must fail before writing.
  U *h = p + word(p + 60);
  W *dir = (W *)(h + 160), saved = *dir;
  *dir = 0xfffffffc;
  assert(install(p) == 10);
  *dir = saved;
  U *first = h + 24 + (word(h + 20) & 65535);
  for (W i = 0; i < (word(h + 4) >> 16); i++) {
    U *sec = first + 40 * i;
    if (addr(sec) == 0x747865742eULL) {
      W oldsize = word(sec + 8);
      *(W *)(sec + 8) = 0x475ffc;
      assert(install(p) == 5);
      *(W *)(sec + 8) = oldsize;
    }
  }
  assert(layout(p) == 0 && word(p + CODE) == 0);

  W irq = 0x4ab008;
  W spare = 0x400100, save = word(p + spare);
  *(W *)(p + spare) = word(p + irq);
  assert(install(p) == 8);
  *(W *)(p + spare) = save;
  // Reject wrong barrier, missing literal and ambiguous code.
  p[irq + 4] ^= 1;
  assert(install(p) == 8);
  p[irq + 4] ^= 1;
  p[0x4a6e48] ^= 1;
  assert(install(p) == 4);
  p[0x4a6e48] ^= 1;
  assert(word(p + CODE) == 0 && word(p + s) == branch(s, t));
  // Vary the SGI register and the destination of the CPU_ON return value.
  *(W *)(p + irq - 4) ^= 3;
  *(W *)(p + irq) ^= 3;
  *(W *)(p + 0x4a6df8) ^= 7;
  *(W *)(p + 0x4a6dfc) ^= 7;
  assert(install(p) == 1);
  assert(target(irq, word(p + irq)) == CODE + SEND);
  assert(word(p + CODE + SEND + 8) == (0xaa0003e9u | (9 << 16)));
  assert(target(s, word(p + s)) == CODE + TIMER);
  assert(install(p) != 1);
  puts("Negative tests and register variation PASS");
  free(p);
}
