"""Read HyperWinDbg marks from stdin. No device or network access."""
import sys
import re

sites = [0x4a6dd0, 0x4a6de4, 0x4a6df0, 0x4a6df4, 0x4a6df8,
         0x4a6e20, 0x4a6e24, 0x4a6e48, 0x4969d0, 0x62d808]
states = ['unknown', 'installed', 'image mismatch', 'section mismatch',
          'instruction mismatch', 'code slot occupied', 'data slots occupied',
          'baseline precondition failed']

def decode(words):
    mark = words[14]
    tag = mark & 0xffff
    if tag not in (0x529a, 0x5239):
        return f'other/baseline tag={tag:04x}'
    status = (mark >> 16) & 255
    label = states[status] if status < len(states) else 'unknown'
    info = [f'tag={tag:04x}', label]
    if tag == 0x529a:
        info.append(f'alternate={(mark >> 24) & 1}')
        if status == 4:
            diff = [hex(v) for i, v in enumerate(sites) if mark & (1 << (32 + i))]
            info.extend(['mismatches=' + ','.join(diff), f'first_word={words[19] >> 32:08x}'])
    if status == 1:
        cores = [str(i+1) for i in range(7) if (words[12] >> (8*i)) & 255 == 0xa1+i]
        info.append('relay_seen=' + (','.join(cores) or 'none'))
    return ' '.join(info)

if __name__ == '__main__':
    for line in sys.stdin:
        hit = re.search(r'\bmarks\s+', line)
        if not hit:
            continue
        try:
            words = [int(x, 16) for x in line[hit.end():].split()[:20]]
        except ValueError:
            continue
        if len(words) == 20 and any(words):
            print(line[:hit.start()].strip(), decode(words))
