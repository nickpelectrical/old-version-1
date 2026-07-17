#!/usr/bin/env python3
from pathlib import Path
import re

def main():
    app = Path('app.py')
    t = app.read_text(encoding='utf-8')
    m = re.search(r'_MOTION_LAB_ALLOW = frozenset\(\{([\s\S]*?)\}\)', t)
    if not m:
        raise SystemExit('allow missing')
    block = m.group(0)
    if '"agent-field.html"' not in block:
        # insert after colosseum-stage if present else after agent-stage
        if '"colosseum-stage.html",' in block:
            new_block = block.replace(
                '"colosseum-stage.html",',
                '"colosseum-stage.html",\n    "agent-field.html",',
                1,
            )
        elif '"agent-stage.html",' in block:
            new_block = block.replace(
                '"agent-stage.html",',
                '"agent-stage.html",\n    "agent-field.html",',
                1,
            )
        else:
            raise SystemExit('no insert point in allow')
        t = t[:m.start()] + new_block + t[m.end():]
        app.write_text(t, encoding='utf-8')
        print('inserted agent-field into allowlist')
    else:
        print('agent-field already in allowlist frozenset')
    # verify
    m2 = re.search(r'_MOTION_LAB_ALLOW = frozenset\(\{([\s\S]*?)\}\)', app.read_text(encoding='utf-8'))
    print('verify', '"agent-field.html"' in m2.group(0))
    print('DONE')

if __name__ == '__main__':
    main()
