#!/usr/bin/env python3
from pathlib import Path

def main():
    app = Path('app.py')
    t = app.read_text(encoding='utf-8')
    changed = False
    if 'agent-field.html' not in t:
        for needle in ('"agent-hop-in.html",', '"agent-stage.html",', '"colosseum-stage.html",'):
            if needle in t:
                t = t.replace(needle, needle + '\n    "agent-field.html",', 1)
                changed = True
                break
        if not changed:
            raise SystemExit('cannot insert agent-field')
    if 'shot_meshy6_multi.glb' not in t:
        for needle in ('"mclaren_765lt.glb",', '"meshy6_character.glb",'):
            if needle in t:
                t = t.replace(needle, needle + '\n    "shot_meshy6_multi.glb",', 1)
                break
    app.write_text(t, encoding='utf-8')
    print('agent-field', 'agent-field.html' in app.read_text())
    print('shot', 'shot_meshy6_multi.glb' in app.read_text())
    print('DONE')

if __name__ == '__main__':
    main()
