#!/usr/bin/env python3
"""Generate subtitles (ASS karaoke)."""
import json, pathlib
cfg_path = pathlib.Path('work/render_config.json')
if not cfg_path.exists():
    raise SystemExit(0)
cfg = json.loads(cfg_path.read_text(encoding='utf-8'))
sub = cfg.get('subtitles') or {}
if not sub.get('enabled'):
    print('no subtitles')
    raise SystemExit(0)
text = ' '.join(str(sub.get('text') or '').split())
if not text:
    raise SystemExit(0)
words = text.split(' ')
chunks = []
cur = []
for word in words:
    candidate = ' '.join(cur + [word])
    if cur and (len(cur) >= 5 or len(candidate) > 32):
        chunks.append(' '.join(cur))
        cur = [word]
    else:
        cur.append(word)
if cur:
    chunks.append(' '.join(cur))
chunks = chunks[:40]
duration = float(cfg.get('duration') or 12)
# Karaoke real: usar WordBoundary de edge-tts si estan disponibles.
wb_path = pathlib.Path('work/word_boundaries.json')
boundaries = []
if wb_path.exists():
    try:
        boundaries = json.loads(wb_path.read_text(encoding='utf-8'))
    except Exception:
        boundaries = []
# Construir lista plana de palabras con tiempos.
wb_words = []
for b in boundaries:
    wb_words.append((b.get('text',''), float(b.get('offset',0)), float(b.get('offset',0))+float(b.get('duration',0))))
# Mapear cada chunk a sus tiempos reales (secuencial por palabra).
chunk_times = []
cursor = 0
for chunk in chunks:
    cw = chunk.split()
    n = len(cw)
    if wb_words and cursor + n <= len(wb_words):
        start_t = wb_words[cursor][1]
        end_t = wb_words[cursor + n - 1][2]
        cursor += n
    else:
        # fallback: reparto por caracteres
        start_t = None
        end_t = None
    chunk_times.append((start_t, end_t))
# Si no hay boundaries validos, usar fallback por caracteres para todos.
if not wb_words:
    total_chars = sum(len(c) for c in chunks) or 1
    start_cs = 15
    available_cs = max(100, int((duration - 0.3) * 100))
    limit_cs = max(200, int(duration * 100))
    # reconstruir chunk_times con fallback
    chunk_times = []
    acc = start_cs
    for chunk in chunks:
        share = available_cs * len(chunk) / total_chars
        dur_cs = max(40, int(share))
        if acc + dur_cs > limit_cs:
            dur_cs = max(20, limit_cs - acc)
        chunk_times.append((acc/100.0, (acc+dur_cs)/100.0))
        acc += dur_cs
else:
    # normalizar: si algun chunk no tiene tiempo, usar fallback local
    acc = 0.15
    for i,(st,en) in enumerate(chunk_times):
        if st is None:
            share = (available_cs if False else 100) * len(chunks[i]) / (sum(len(c) for c in chunks) or 1)
            dur = max(0.4, share)
            chunk_times[i] = (acc, acc+dur)
            acc += dur

def ass_color(hex_value, default):
    value = hex_value or default
    try:
        r, g, b = value[1:3], value[3:5], value[5:7]
        return ('&H00' + b + g + r).upper()
    except Exception:
        return ('&H00' + default[5:7] + default[3:5] + default[1:3]).upper()

def clean(value):
    return str(value).replace('\\', '').replace('{', '').replace('}', '').replace('\n', ' ')

def ts(cs):
    cs = max(0, int(cs))
    h = cs // 360000
    m = (cs % 360000) // 6000
    s = (cs % 6000) // 100
    c = cs % 100
    return f'{h}:{m:02d}:{s:02d}.{c:02d}'

style = sub.get('style') or 'clasico'
position = sub.get('position') or 'abajo'
alignment = {'arriba': 8, 'centro': 5, 'abajo': 2}.get(position, 2)
primary = ass_color(sub.get('color'), '#ffffff')
secondary = primary
outline_colour = '&H00000000'
back_colour = '&H00000000'
border_style = 1
outline = 3 if sub.get('outline', True) is not False else 0
shadow = 0
karaoke = False
if style == 'bloque':
    border_style = 3
    outline = 10
    outline_colour = '&H66000000'
    back_colour = '&H66000000'
elif style == 'karaoke':
    karaoke = True
    secondary = primary
    primary = ass_color(sub.get('highlight'), '#ffe066')
style_line = (
    'Style: Default,DejaVu Sans,58,' + primary + ',' + secondary + ',' + outline_colour + ',' + back_colour
    + ',-1,0,0,0,100,100,0,0,' + str(border_style) + ',' + str(outline) + ',' + str(shadow) + ',' + str(alignment) + ',80,80,180,1'
)
lines = [
    '[Script Info]',
    'ScriptType: v4.00+',
    'PlayResX: 1080',
    'PlayResY: 1920',
    'WrapStyle: 2',
    '',
    '[V4+ Styles]',
    'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding',
    style_line,
    '',
    '[Events]',
    'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text',
]
phrase_count = 0
wb_cursor = [0]
for i, chunk in enumerate(chunks):
    st, en = chunk_times[i]
    start = int(round(st * 100))
    end = int(round(en * 100))
    if end <= start:
        end = start + 40
    if karaoke:
        parts = chunk.split(' ')
        if wb_words and wb_cursor[0] + len(parts) <= len(wb_words):
            # tiempos reales por palabra
            segs = []
            for w in parts:
                if wb_cursor[0] < len(wb_words):
                    wst = int(round(wb_words[wb_cursor[0]][1] * 100))
                    wen = int(round(wb_words[wb_cursor[0]][2] * 100))
                    dur = max(1, wen - wst)
                    segs.append('{' + '\\kf' + str(dur) + '}' + clean(w))
                    wb_cursor[0] += 1
            phrase = ' '.join(segs) if segs else ' '.join('{\\kf' + str(max(1, int(round((end-start)/max(1,len(parts)))))) + '}' + clean(w) for w in parts)
        else:
            per = max(1, int(round((end - start) / max(1, len(parts)))))
            phrase = ' '.join('{\\kf' + str(per) + '}' + clean(w) for w in parts)
    else:
        phrase = clean(chunk)
    lines.append(f'Dialogue: 0,{ts(start)},{ts(end)},Default,,0,0,0,,{phrase}')
    phrase_count += 1
pathlib.Path('work/captions.ass').write_text('\n'.join(lines) + '\n', encoding='utf-8')
print('subtitles generated:', phrase_count, 'phrases')
