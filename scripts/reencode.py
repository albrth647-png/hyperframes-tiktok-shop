#!/usr/bin/env python3
"""Re-encode for compatibility."""
import json, os, pathlib, shutil, subprocess, urllib.request
cfg = {}
cfg_path = pathlib.Path('work/render_config.json')
if cfg_path.exists():
    cfg = json.loads(cfg_path.read_text(encoding='utf-8'))
video_file = os.environ.get('VIDEO_FILE') or 'video.mp4'
raw_path = 'out/raw-' + video_file
out_path = 'out/' + video_file
font = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'

# Filtros de color.
vf = []
filters = (cfg.get('filters') or {}).get('ffmpeg') or ''
if filters:
    vf.append(filters)

# Subtitulos quemados.
sub = cfg.get('subtitles') or {}
if sub.get('enabled') and pathlib.Path('work/captions.ass').exists():
    vf.append('ass=work/captions.ass')

# Marca: textos superpuestos.
brand = cfg.get('brand') or {}
if brand:
    # Marca renderizada en el HTML del template (personalizacion), no con drawtext.
    print('brand en HTML:', list((brand or {}).keys()))

# Re-codificacion base.
cmd = ['ffmpeg', '-y', '-i', raw_path]
if vf:
    cmd.extend(['-vf', ','.join(vf)])
cmd.extend(['-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', out_path])
subprocess.run(cmd, check=True)
pathlib.Path(raw_path).unlink(missing_ok=True)

# MusicTrack: mezcla musica de fondo generada con el audio del video.
music_cfg = cfg.get('music') or {}
if music_cfg.get('mood'):
    mood = music_cfg['mood']
    vol = float(music_cfg.get('volume', 0.2))
    duration = int(cfg.get('duration') or 15)
    freq = {'energetico': 330, 'elegante': 220, 'divertido': 277, 'relajado': 174, 'tenso': 146}.get(mood, 220)
    music_path = pathlib.Path('work/music.wav')
    gen = ['ffmpeg', '-y', '-f', 'lavfi', '-i', 'sine=frequency=' + str(freq) + ':duration=' + str(duration), '-af', 'tremolo=f=4:d=0.4,afade=t=in:st=0:d=0.5,afade=t=out:st=' + str(max(0, duration-1)) + ':d=1,volume=' + str(vol), str(music_path)]
    subprocess.run(gen, check=True, capture_output=True)
    if music_path.exists() and music_path.stat().st_size > 0:
        mixed = 'out/music-' + video_file
        probe = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a', '-show_entries', 'stream=index', '-of', 'csv=p=0', out_path], capture_output=True, text=True)
        has_audio = bool(probe.stdout.strip())
        if has_audio:
            mix_cmd = [
                'ffmpeg', '-y', '-i', out_path, '-i', str(music_path),
                '-filter_complex', '[1:a]volume=' + str(vol) + '[mus];[0:a][mus]amix=inputs=2:duration=first:weights=1 1[a]',
                '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', mixed
            ]
        else:
            mix_cmd = [
                'ffmpeg', '-y', '-i', out_path, '-i', str(music_path),
                '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', mixed
            ]
        subprocess.run(mix_cmd, check=True)
        pathlib.Path(out_path).unlink(missing_ok=True)
        pathlib.Path(mixed).rename(out_path)
        print('music aplicada:', mood)

# SFX: mezcla un efecto de sonido corto con el audio del video.
sfx_cfg = cfg.get('sfx') or {}
if sfx_cfg.get('preset'):
    preset = sfx_cfg['preset']
    vol = float(sfx_cfg.get('volume', 0.6))
    sfx_map = {
        'whoosh': 'whoosh-cinematic.mp3',
        'pop': 'pop.mp3',
        'ding': 'chime.mp3',
        'click': 'click.mp3',
    }
    sfx_src = pathlib.Path('agent/skills/media-use/audio/assets/sfx') / sfx_map.get(preset, 'whoosh-short.mp3')
    if not sfx_src.exists():
        sfx_src = pathlib.Path('agent/skills/media-use/audio/assets/sfx/whoosh-short.mp3')
    sfx_path = pathlib.Path('work/sfx.wav')
    # Usar el SFX real del repo (mp3 con licencia comercial) en lugar de un seno sintetizado.
    shutil.copy2(sfx_src, sfx_path.with_suffix('.mp3'))
    sfx_path = sfx_path.with_suffix('.mp3')
    print('sfx real:', sfx_src.name)
    if sfx_path.exists() and sfx_path.stat().st_size > 0:
        mixed = 'out/mixed-' + video_file
        probe = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a', '-show_entries', 'stream=index', '-of', 'csv=p=0', out_path], capture_output=True, text=True)
        has_audio = bool(probe.stdout.strip())
        if has_audio:
            mix_cmd = [
                'ffmpeg', '-y', '-i', out_path, '-i', str(sfx_path),
                '-filter_complex', '[1:a]volume=' + str(vol) + '[sfx];[0:a][sfx]amix=inputs=2:duration=first:weights=1 1[a]',
                '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', mixed
            ]
        else:
            mix_cmd = [
                'ffmpeg', '-y', '-i', out_path, '-i', str(sfx_path),
                '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', mixed
            ]
        subprocess.run(mix_cmd, check=True)
        pathlib.Path(out_path).unlink(missing_ok=True)
        pathlib.Path(mixed).rename(out_path)
        print('sfx aplicado:', preset)

# Logo superpuesto (segunda pasada) si se proporciono.
logo_url = (brand or {}).get('logoUrl')
if logo_url:
    logo_path = pathlib.Path('work/brand-logo.png')
    try:
        urllib.request.urlretrieve(logo_url, logo_path)
    except Exception as e:
        print('logo no descargado:', e)
        logo_path = None
    if logo_path and logo_path.exists() and logo_path.stat().st_size > 0:
        branded = 'out/branded-' + video_file
        logo_y = 80 if (brand.get('position') or 'abajo') == 'arriba' else 1920 - 180
        overlay_cmd = [
            'ffmpeg', '-y', '-i', out_path, '-i', str(logo_path),
            '-filter_complex', '[1:v]scale=120:-1[logo];[0:v][logo]overlay=W-w-40:' + str(logo_y),
            '-c:a', 'copy', '-movflags', '+faststart', branded
        ]
        subprocess.run(overlay_cmd, check=True)
        pathlib.Path(out_path).unlink(missing_ok=True)
        pathlib.Path(branded).rename(out_path)
        print('logo aplicado')
