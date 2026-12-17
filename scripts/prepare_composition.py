#!/usr/bin/env python3
"""Prepare composition."""
import os, re, json, html, shutil, pathlib
tpl = (os.environ.get('TEMPLATE') or 'blender').strip()
if not os.path.isdir(os.path.join('templates', tpl)):
    tpl = 'blender'
try:
    duration = int(float(os.environ.get('DURATION') or 12))
except Exception:
    duration = 12

# Valida options (fail closed) antes de preparar el render.
raw_options = (os.environ.get('OPTIONS') or '').strip()
options = {}
if raw_options:
    try:
        options = json.loads(raw_options)
    except Exception:
        raise SystemExit('options no es JSON valido')
    if not isinstance(options, dict):
        raise SystemExit('options debe ser un objeto JSON')
    allowed_keys = {
        'scenes', 'motion', 'transitions', 'text', 'subtitles', 'voice',
        'musicTrack', 'sfx', 'background', 'filters', 'photo', 'format', 'brand',
    }
    unknown = [k for k in options if k not in allowed_keys]
    if unknown:
        raise SystemExit(f'options con claves no permitidas: {unknown}')
    if len(json.dumps(options, ensure_ascii=False).encode('utf-8')) > 20480:
        raise SystemExit('options supera 20 KB')
    allowed_fields = {
        'text': {'color', 'shadow', 'outline'},
        'subtitles': {'enabled', 'style', 'position', 'color', 'highlight', 'outline'},
        'voice': {'enabled', 'locale', 'gender', 'rate', 'pitch'},
        'background': {'preset', 'color', 'lighting'},
        'filters': {'preset', 'intensity', 'contrast', 'brightness', 'saturation', 'vignette', 'grain'},
        'photo': {'cutout', 'shadow', 'reflection'},
        'scenes': set(), 'motion': {'preset', 'speed'}, 'transitions': {'type'}, 'musicTrack': {'mood', 'volume'},
        'sfx': {'preset', 'volume'}, 'format': {'aspect', 'resolution', 'fps'}, 'brand': {'handle', 'cta', 'position', 'logoUrl', 'discount', 'shippingFree', 'priceTag'},
    }
    for key, value in options.items():
        if not isinstance(value, dict):
            raise SystemExit(f'options.{key} debe ser un objeto')
        unknown_fields = [f for f in value if f not in allowed_fields.get(key, set())]
        if unknown_fields:
            raise SystemExit(f'options.{key} con campos no permitidos: {unknown_fields}')

def hex_color(value, fallback):
    if value is None:
        return fallback
    if not isinstance(value, str) or not re.match(r'^#[0-9a-fA-F]{6}$', value):
        raise SystemExit(f'color invalido: {value}')
    return value.lower()

try:
    benefits = json.loads(os.environ.get('PRODUCT_BENEFITS') or '[]')
    if not isinstance(benefits, list):
        benefits = []
except Exception:
    benefits = []
benefits = [str(b) for b in benefits if isinstance(b, str)][:5]

# Voz: acento, genero, velocidad y tono.
voice_opts = options.get('voice', {})
voice_map = {
    ('es-MX', 'femenina'): 'es-MX-DaliaNeural',
    ('es-MX', 'masculina'): 'es-MX-JorgeNeural',
    ('es-ES', 'femenina'): 'es-ES-ElviraNeural',
    ('es-ES', 'masculina'): 'es-ES-AlvaroNeural',
    ('es-CO', 'femenina'): 'es-CO-SalomeNeural',
    ('es-CO', 'masculina'): 'es-CO-GonzaloNeural',
    ('es-AR', 'femenina'): 'es-AR-ElenaNeural',
    ('es-AR', 'masculina'): 'es-AR-TomasNeural',
    ('es-US', 'femenina'): 'es-US-PalomaNeural',
    ('es-US', 'masculina'): 'es-US-AlonsoNeural',
}
locale = voice_opts.get('locale', 'es-AR')
gender = voice_opts.get('gender', 'masculina')
if (locale, gender) not in voice_map:
    raise SystemExit(f'voz no soportada: {locale}/{gender}')
rate = voice_opts.get('rate', 1.0)
pitch = voice_opts.get('pitch', 0)
if isinstance(rate, bool) or not isinstance(rate, (int, float)) or rate < 0.5 or rate > 2:
    raise SystemExit('voice.rate fuera de rango')
if isinstance(pitch, bool) or not isinstance(pitch, (int, float)) or pitch < -20 or pitch > 20:
    raise SystemExit('voice.pitch fuera de rango')
voice_enabled = voice_opts.get('enabled', True) is not False
rate_int = int(round((float(rate) - 1) * 100))
pitch_int = int(round(float(pitch)))
voice_cfg = {
    'enabled': voice_enabled,
    'locale': locale,
    'gender': gender,
    'voice': voice_map[(locale, gender)],
    'rate': rate_int,
    'pitch': pitch_int,
    'rate_str': f'{rate_int:+d}%',
    'pitch_str': f'{pitch_int:+d}Hz',
}

# Subtitulos (se queman despues con ffmpeg/libass).
sub_opts = options.get('subtitles', {})
sub_style = sub_opts.get('style', 'clasico')
sub_pos = sub_opts.get('position', 'abajo')
if sub_style not in ('karaoke', 'bloque', 'clasico'):
    raise SystemExit('subtitles.style invalido')
if sub_pos not in ('arriba', 'centro', 'abajo'):
    raise SystemExit('subtitles.position invalida')
sub_color = hex_color(sub_opts.get('color'), '#ffffff')
sub_highlight = hex_color(sub_opts.get('highlight'), '#ffe066')
sub_outline = sub_opts.get('outline', True) is not False
sub_enabled = bool(sub_opts) and sub_opts.get('enabled', True) is not False
subtitle_text = (os.environ.get('SRT_TEXT') or '').strip()
if not subtitle_text:
    voice_file = pathlib.Path('voice.txt')
    if voice_file.exists():
        subtitle_text = voice_file.read_text(encoding='utf-8').strip()
if not subtitle_text:
    sub_enabled = False

# Texto: color, sombra y contorno.
text_opts = options.get('text', {}) if isinstance(options.get('text'), dict) else {}
text_color = hex_color(text_opts.get('color'), None)
text_shadow = text_opts.get('shadow') is True
text_outline = text_opts.get('outline') is True
custom_css = []
text_selectors = '#root h1, #root h2, #root #title'
if text_color:
    custom_css.append(f'{text_selectors}, #root .subtitle, #root .sub {{ color: {text_color} !important; }}')
if text_shadow:
    custom_css.append(f'{text_selectors}, #root .subtitle, #root .sub {{ text-shadow: 0 8px 26px rgba(0,0,0,0.55) !important; }}')
if text_outline:
    custom_css.append(f'{text_selectors} {{ -webkit-text-stroke: 2px rgba(0,0,0,0.75); paint-order: stroke fill; }}')

# Filtros (se aplican con ffmpeg en la re-codificacion).
filter_opts = options.get('filters', {}) if isinstance(options.get('filters'), dict) else {}
preset_filters = {
    'vivido': {'contrast': 1.08, 'saturation': 1.25},
    'calido': {'contrast': 1.02, 'saturation': 1.08, 'colorbalance': 'rs=0.08:gs=0.03:bs=-0.05'},
    'frio': {'contrast': 1.02, 'saturation': 1.05, 'colorbalance': 'rs=-0.05:gs=0.01:bs=0.08'},
    'cine': {'contrast': 1.12, 'saturation': 0.90, 'colorbalance': 'rs=0.02:gs=0.0:bs=0.02'},
    'blanco-negro': {'contrast': 1.05, 'saturation': 0.0},
    'vintage': {'contrast': 0.95, 'saturation': 0.75, 'colorbalance': 'rs=0.06:gs=0.02:bs=-0.04'},
}
preset = filter_opts.get('preset')
if preset is not None and preset not in preset_filters:
    raise SystemExit(f'filters.preset invalido: {preset}')
intensity = filter_opts.get('intensity', 1.0)
if isinstance(intensity, bool) or not isinstance(intensity, (int, float)) or intensity < 0 or intensity > 1:
    raise SystemExit('filters.intensity fuera de rango')
contrast = 1.0
brightness = 0.0
saturation = 1.0
colorbalance = None
grayscale = False
if preset:
    base = preset_filters[preset]
    contrast = 1.0 + (base.get('contrast', 1.0) - 1.0) * float(intensity)
    saturation = 1.0 + (base.get('saturation', 1.0) - 1.0) * float(intensity)
    colorbalance = base.get('colorbalance')
    if preset == 'blanco-negro':
        grayscale = True
for field_name in ('contrast', 'brightness', 'saturation'):
    if field_name in filter_opts:
        val = filter_opts[field_name]
        if isinstance(val, bool) or not isinstance(val, (int, float)) or val < -100 or val > 100:
            raise SystemExit(f'filters.{field_name} fuera de rango')
        if field_name == 'contrast':
            contrast = 1.0 + float(val) / 100.0
        elif field_name == 'brightness':
            brightness = float(val) / 100.0
        else:
            saturation = max(0.0, 1.0 + float(val) / 100.0)
vignette = filter_opts.get('vignette') is True
grain = filter_opts.get('grain') is True
filter_parts = []
if grayscale:
    filter_parts.append('hue=s=0')
elif abs(contrast - 1.0) > 1e-6 or abs(brightness) > 1e-6 or abs(saturation - 1.0) > 1e-6:
    filter_parts.append(f'eq=contrast={contrast:.3f}:brightness={brightness:.3f}:saturation={saturation:.3f}')
if colorbalance and not grayscale:
    filter_parts.append('colorbalance=' + colorbalance)
if vignette:
    filter_parts.append('vignette=PI/5')
if grain:
    filter_parts.append('noise=alls=10:allf=t')
filter_ffmpeg = ','.join(filter_parts)

# Formato: resolucion y fps (aspecto fijo 9:16 en las plantillas actuales).
format_opts = options.get('format', {}) if isinstance(options.get('format'), dict) else {}
format_aspect = format_opts.get('aspect', '9:16')
if format_aspect not in ('9:16',):
    raise SystemExit('format.aspect invalido (solo 9:16 por ahora)')
format_resolution = format_opts.get('resolution', '1080p')
if format_resolution not in ('720p', '1080p', '1440p', '2k', '4k'):
    raise SystemExit('format.resolution invalido')
format_fps = format_opts.get('fps', 30)
if isinstance(format_fps, bool) or not isinstance(format_fps, int) or format_fps not in (24, 30, 60):
    raise SystemExit('format.fps invalido')
format_cfg = {'aspect': format_aspect, 'resolution': format_resolution, 'fps': format_fps}

# Marca: handle, CTA, logo y etiquetas.
brand_opts = options.get('brand', {}) if isinstance(options.get('brand'), dict) else {}
brand_handle = brand_opts.get('handle')
if brand_handle is not None:
    if not isinstance(brand_handle, str) or not brand_handle.strip() or len(brand_handle) > 50 or not re.match(r'^@?[A-Za-z0-9._-]+$', brand_handle):
        raise SystemExit('brand.handle invalido')
    brand_handle = brand_handle.strip()
brand_cta = brand_opts.get('cta')
if brand_cta is not None:
    if not isinstance(brand_cta, str) or not brand_cta.strip() or len(brand_cta) > 80:
        raise SystemExit('brand.cta invalido')
    brand_cta = brand_cta.strip()
brand_position = brand_opts.get('position', 'abajo')
if brand_position not in ('arriba', 'centro', 'abajo'):
    raise SystemExit('brand.position invalido')
brand_logo_url = brand_opts.get('logoUrl')
if brand_logo_url is not None:
    if not isinstance(brand_logo_url, str) or not brand_logo_url.startswith('https://') or len(brand_logo_url) > 500:
        raise SystemExit('brand.logoUrl invalido')
brand_discount = brand_opts.get('discount')
if brand_discount is not None:
    if not isinstance(brand_discount, str) or not brand_discount.strip() or len(brand_discount) > 30:
        raise SystemExit('brand.discount invalido')
    brand_discount = brand_discount.strip()
brand_shipping_free = bool(brand_opts.get('shippingFree')) if 'shippingFree' in brand_opts else False
brand_price_tag = bool(brand_opts.get('priceTag')) if 'priceTag' in brand_opts else False
brand_cfg = {
    'handle': brand_handle,
    'cta': brand_cta,
    'position': brand_position,
    'logoUrl': brand_logo_url,
    'discount': brand_discount,
    'shippingFree': brand_shipping_free,
    'priceTag': brand_price_tag,
}
if not any(v not in (None, False) for v in brand_cfg.values()):
    brand_cfg = {}

# Fondo y foto: solo clean-studio declara estas capacidades.
if tpl == 'clean-studio':
    bg_opts = options.get('background')
    if isinstance(bg_opts, dict):
        bg_preset = bg_opts.get('preset', 'marmol')
        if bg_preset not in ('color-liso', 'degradado', 'marmol', 'madera', 'podio', 'cocina', 'bano', 'exterior', 'desenfoque'):
            raise SystemExit('background.preset invalido')
        bg_color = hex_color(bg_opts.get('color'), '#f6f0e6')
        lighting = bg_opts.get('lighting', 'suave')
        if lighting not in ('suave', 'intensa', 'lateral', 'cenital'):
            raise SystemExit('background.lighting invalido')
        if bg_preset == 'color-liso':
            custom_css.append(f'.backdrop {{ background: {bg_color} !important; }}')
            custom_css.append(f'.surface {{ background-color: {bg_color} !important; background-image: none !important; }}')
            custom_css.append('.veins { opacity: 0 !important; }')
        elif bg_preset == 'degradado':
            custom_css.append(f'.backdrop {{ background: linear-gradient(180deg, #fffdf8 0%, {bg_color} 100%) !important; }}')
            custom_css.append(f'.surface {{ background-color: {bg_color} !important; background-image: none !important; }}')
            custom_css.append('.veins { opacity: 0 !important; }')
        elif bg_preset == 'madera':
            custom_css.append('.backdrop { background: linear-gradient(180deg, #efe2cf 0%, #d9bfa0 100%) !important; }')
            custom_css.append('.surface { background-color: #b98a5e !important; background-image: linear-gradient(180deg, rgba(255,255,255,0.18), rgba(0,0,0,0.12)) !important; }')
            custom_css.append('.veins { opacity: 0 !important; }')
        elif bg_preset == 'podio':
            custom_css.append('.backdrop { background: radial-gradient(ellipse 70% 45% at 50% 22%, #ffffff 0%, #d9cbb8 100%) !important; }')
            custom_css.append('.surface { background-color: #d8c7b0 !important; background-image: none !important; }')
            custom_css.append('.veins { opacity: 0 !important; }')
        elif bg_preset == 'cocina':
            custom_css.append('.backdrop { background: linear-gradient(180deg, #eef2f3 0%, #dfe7ea 100%) !important; }')
            custom_css.append('.surface { background-color: #f7f7f5 !important; background-image: none !important; }')
            custom_css.append('.veins { opacity: 0 !important; }')
        elif bg_preset == 'bano':
            custom_css.append('.backdrop { background: linear-gradient(180deg, #eaf4f5 0%, #d5e8eb 100%) !important; }')
            custom_css.append('.surface { background-color: #ffffff !important; background-image: none !important; }')
            custom_css.append('.veins { opacity: 0 !important; }')
        elif bg_preset == 'exterior':
            custom_css.append('.backdrop { background: linear-gradient(180deg, #cfe3f5 0%, #e8f0e0 100%) !important; }')
            custom_css.append('.surface { background-color: #cbbda6 !important; background-image: none !important; }')
            custom_css.append('.veins { opacity: 0.1 !important; }')
        elif bg_preset == 'desenfoque':
            custom_css.append('.backdrop { background: linear-gradient(180deg, #f7f3ec 0%, #e7e0d3 100%) !important; }')
            custom_css.append('.surface { background-color: rgba(255,255,255,0.65) !important; background-image: none !important; }')
            custom_css.append('.veins { opacity: 0.12 !important; }')
        if lighting == 'intensa':
            custom_css.append('.backdrop { filter: brightness(1.08) !important; }')
        elif lighting == 'lateral':
            custom_css.append('.backdrop { background-position: 10% 20% !important; }')
    photo_opts = options.get('photo')
    if isinstance(photo_opts, dict):
        if photo_opts.get('shadow') is False:
            custom_css.append('#sh { display: none !important; }')
        if photo_opts.get('reflection') is False:
            custom_css.append('#reflectionWrap { display: none !important; }')

# Movimiento: animacion CSS de la foto del producto.
motion_opts = options.get('motion', {}) if isinstance(options.get('motion'), dict) else {}
motion_preset = motion_opts.get('preset')
motion_speed = motion_opts.get('speed', 'normal')
if motion_preset is not None and motion_preset not in ('zoom-lento', 'ken-burns', 'flotar', 'pulso'):
    raise SystemExit('motion.preset invalido')
if motion_speed not in ('lenta', 'normal', 'rapida'):
    raise SystemExit('motion.speed invalido')
motion_duration = {'lenta': 12, 'normal': 8, 'rapida': 4}.get(motion_speed, 8)
if motion_preset:
    if motion_preset == 'zoom-lento':
        keyframes = '@keyframes motion-anim { from { transform: scale(1); } to { transform: scale(1.12); } }'
    elif motion_preset == 'ken-burns':
        keyframes = '@keyframes motion-anim { from { transform: scale(1) translate(0,0); } to { transform: scale(1.18) translate(-18px,-12px); } }'
    elif motion_preset == 'flotar':
        keyframes = '@keyframes motion-anim { 0% { transform: translateY(0); } 50% { transform: translateY(-24px); } 100% { transform: translateY(0); } }'
    else:
        keyframes = '@keyframes motion-anim { 0% { transform: scale(1); } 50% { transform: scale(1.08); } 100% { transform: scale(1); } }'
    custom_css.append(keyframes)
    custom_css.append('.product { animation: motion-anim ' + str(motion_duration) + 's ease-in-out infinite alternate !important; transform-origin: 50% 100% !important; }')

# Transiciones: efecto CSS de entrada del video.
trans_opts = options.get('transitions', {}) if isinstance(options.get('transitions'), dict) else {}
trans_type = trans_opts.get('type')
if trans_type is not None and trans_type not in ('fundido', 'flash', 'zoom', 'deslizar'):
    raise SystemExit('transitions.type invalido')
if trans_type:
    if trans_type == 'fundido':
        custom_css.append('@keyframes trans-anim { from { opacity: 0; } to { opacity: 1; } }')
        custom_css.append('#root { animation: trans-anim 0.8s ease-out both !important; }')
    elif trans_type == 'flash':
        custom_css.append('@keyframes trans-anim { 0% { opacity: 0; filter: brightness(3); } 100% { opacity: 1; filter: brightness(1); } }')
        custom_css.append('#root { animation: trans-anim 0.6s ease-out both !important; }')
    elif trans_type == 'zoom':
        custom_css.append('@keyframes trans-anim { from { opacity: 0; transform: scale(1.12); } to { opacity: 1; transform: scale(1); } }')
        custom_css.append('#root { animation: trans-anim 0.8s ease-out both !important; transform-origin: 50% 50% !important; }')
    else:
        custom_css.append('@keyframes trans-anim { from { opacity: 0; transform: translateX(-60px); } to { opacity: 1; transform: translateX(0); } }')
        custom_css.append('#root { animation: trans-anim 0.7s ease-out both !important; }')

# SFX: efecto de sonido corto.
sfx_opts = options.get('sfx', {}) if isinstance(options.get('sfx'), dict) else {}
sfx_preset = sfx_opts.get('preset')
if sfx_preset is not None and sfx_preset not in ('whoosh', 'pop', 'ding', 'clic'):
    raise SystemExit('sfx.preset invalido')
sfx_volume = sfx_opts.get('volume', 0.6)
if isinstance(sfx_volume, bool) or not isinstance(sfx_volume, (int, float)) or sfx_volume < 0 or sfx_volume > 1:
    raise SystemExit('sfx.volume invalido')
sfx_cfg = {}
if sfx_preset:
    sfx_cfg = {'preset': sfx_preset, 'volume': float(sfx_volume)}

# MusicTrack: musica de fondo generada.
music_opts = options.get('musicTrack', {}) if isinstance(options.get('musicTrack'), dict) else {}
music_mood = music_opts.get('mood')
if music_mood is not None and music_mood not in ('energetico', 'elegante', 'divertido', 'relajado', 'tenso'):
    raise SystemExit('musicTrack.mood invalido')
music_volume = music_opts.get('volume', 0.2)
if isinstance(music_volume, bool) or not isinstance(music_volume, (int, float)) or music_volume < 0 or music_volume > 1:
    raise SystemExit('musicTrack.volume invalido')
music_cfg = {}
if music_mood:
    music_cfg = {'mood': music_mood, 'volume': float(music_volume)}

# Parsear URLs de fotos (igual que cutout_photo.py).
url = (os.environ.get('PHOTO_URL') or '').strip()
urls = []
raw_urls = (os.environ.get('PHOTO_URLS') or '').strip()
if raw_urls:
    try:
        parsed = json.loads(raw_urls)
        if isinstance(parsed, list):
            urls = [u for u in parsed if isinstance(u, str) and u.strip()]
    except Exception:
        pass
if not url and urls:
    url = urls[0].strip()
if not urls and url:
    urls = [url]

variables = {
    'product_name': os.environ.get('PRODUCT_NAME') or 'Producto',
    'product_description': os.environ.get('PRODUCT_DESCRIPTION') or '',
    'product_price': os.environ.get('PRODUCT_PRICE') or '',
    'product_benefits': benefits,
    'product_photo_urls': urls,
    'product_images': sorted([f for f in os.listdir('img') if f.startswith('product_extra_')]) if os.path.isdir('img') else [],
    'brand': brand_cfg,
    'template': tpl,
    'duration': duration,
    'style': os.environ.get('STYLE') or 'producto',
    'music': (os.environ.get('MUSIC') or 'true').strip().lower() != 'false',
    'srt_text': os.environ.get('SRT_TEXT') or '',
    'options': options,
}
render_config = {
    'duration': duration,
    'voice': voice_cfg,
    'format': format_cfg,
    'brand': brand_cfg,
    'sfx': sfx_cfg,
    'music': music_cfg,
    'subtitles': {
        'enabled': sub_enabled,
        'style': sub_style,
        'position': sub_pos,
        'color': sub_color,
        'highlight': sub_highlight,
        'outline': sub_outline,
        'text': subtitle_text,
    },
    'filters': {'ffmpeg': filter_ffmpeg},
}

work = pathlib.Path('work')
if work.exists():
    shutil.rmtree(work)
work.mkdir()
src = pathlib.Path('templates') / tpl / 'index.html'
text = src.read_text(encoding='utf-8')
text = text.replace('{{PRODUCT_NAME}}', html.escape(variables['product_name']))
text = text.replace('{{PRODUCT_PRICE}}', html.escape(variables['product_price']))
text = text.replace('{{PRODUCT_DESCRIPTION}}', html.escape(variables['product_description']))
text = text.replace('{{DURATION}}', str(duration))
if not voice_enabled:
    text = re.sub(r'<audio[^>]*\bid=["\']voice["\'][^>]*>\s*</audio>\s*', '', text)
safe_vars = json.dumps(variables, ensure_ascii=False).replace('</', '<\\/')
head_extra = '<script>window.__VIDEO_VARIABLES__ = ' + safe_vars + ';</script>\n'
# beats.json: parsear SRT en beats para timing de escenas.
import re as _re
_beats = []
_srt = os.environ.get('SRT_TEXT') or ''
for _m in _re.finditer(r'(\d+)\n(\d{2}):(\d{2}):(\d{2}),(\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2}),(\d{3})\n(.*?)(?=\n\n|\Z)', _srt, _re.S):
    def _t(h,m,sec,ms): return int(h)*3600+int(m)*60+int(sec)+int(ms)/1000.0
    _beats.append({'start': _t(_m.group(2),_m.group(3),_m.group(4),_m.group(5)), 'end': _t(_m.group(6),_m.group(7),_m.group(8),_m.group(9)), 'text': _m.group(10).strip()})
if _beats:
    head_extra += '<script>window.__BEATS__ = ' + json.dumps(_beats, ensure_ascii=False) + ';</script>\n'
    _intervals = [_beats[i+1]['start'] - _beats[i]['start'] for i in range(len(_beats)-1)]
    _beat_interval = (sum(_intervals)/len(_intervals)) if _intervals else 0.5
    head_extra += '<script>window.__BEAT_INTERVAL__ = ' + repr(round(_beat_interval, 4)) + ';</script>\n'
    (work / 'beats.json').write_text(json.dumps(_beats, ensure_ascii=False, indent=2), encoding='utf-8')

# Music beat interval (BPM) para beat grid de cortes de escena.
_music_beat = 0.5  # default 120 BPM
_music_manifest = pathlib.Path('music/manifest.json')
if _music_manifest.exists():
    try:
        _mm = json.loads(_music_manifest.read_text(encoding='utf-8'))
        _mood = (music_cfg.get('mood') if isinstance(music_cfg, dict) else None)
        # mapear mood espanol a ingles
        _mood_map = {'energetico': 'energetic', 'elegante': 'ambient', 'divertido': 'playful', 'relajado': 'lofi', 'tenso': 'cinematic'}
        _mood_en = _mood_map.get(_mood, _mood)
        if _mood_en and _mood_en in _mm:
            _bpm = _mm[_mood_en].get('bpm', 120)
            if _bpm:
                _music_beat = 60.0 / float(_bpm)
    except Exception:
        pass
head_extra += '<script>window.__MUSIC_BEAT__ = ' + repr(round(_music_beat, 4)) + ';</script>\n'
if custom_css:
    head_extra += '<style id="custom-option-style">\n' + '\n'.join(custom_css) + '\n</style>\n'
text = text.replace('</head>', head_extra + '</head>', 1)
(work / 'index.html').write_text(text, encoding='utf-8')
(work / 'variables.json').write_text(json.dumps(variables, ensure_ascii=False, indent=2), encoding='utf-8')
(work / 'render_config.json').write_text(json.dumps(render_config, ensure_ascii=False, indent=2), encoding='utf-8')
shutil.copytree('img', work / 'img')
if pathlib.Path('fonts').is_dir():
    shutil.copytree('fonts', work / 'fonts', dirs_exist_ok=True)
tpl_img = src.parent / 'img'
if tpl_img.is_dir():
    for item in tpl_img.iterdir():
        if item.is_file():
            shutil.copy2(item, work / 'img' / item.name)
print('template:', tpl, 'duration:', duration, 'options:', sorted(options.keys()), 'voice:', voice_cfg['voice'], 'filters:', filter_ffmpeg or 'none', 'subtitles:', sub_enabled, 'format:', format_cfg, 'brand:', brand_cfg)
