#!/usr/bin/env python3
"""Ajustar duracion a la voz."""
import json, pathlib, subprocess
cfg_path = pathlib.Path('work/render_config.json')
if not cfg_path.exists():
    raise SystemExit(0)
cfg = json.loads(cfg_path.read_text(encoding='utf-8'))
voice_cfg = cfg.get('voice') or {}
if voice_cfg.get('enabled') is False:
    print('voice disabled; duracion sin cambio')
    raise SystemExit(0)
vp = pathlib.Path('work/voice.mp3')
if not vp.exists() or vp.stat().st_size == 0:
    print('sin voice.mp3; duracion sin cambio')
    raise SystemExit(0)
out = subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','default=noprint_wrappers=1:nokey=1',str(vp)], capture_output=True, text=True)
try:
    vdur = float(out.stdout.strip())
except ValueError:
    print('ffprobe fallo:', out.stderr); raise SystemExit(0)
new_dur = round(vdur + 1.5, 2)
old_dur = float(cfg.get('duration') or 12)
if abs(new_dur - old_dur) < 0.1:
    print('duracion similar:', new_dur); raise SystemExit(0)
cfg['duration'] = new_dur
cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding='utf-8')
idx = pathlib.Path('work/index.html')
if idx.exists():
    t = idx.read_text(encoding='utf-8')
    # reemplazar data-duration del root y {{DURATION}} residual
    import re
    t = re.sub(r'data-duration="[0-9.]+"', 'data-duration="' + str(new_dur) + '"', t, count=1)
    t = t.replace(str(old_dur), str(new_dur))
    idx.write_text(t, encoding='utf-8')
print('duracion ajustada:', old_dur, '->', new_dur)
