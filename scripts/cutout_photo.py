#!/usr/bin/env python3
"""Cut out product photo (optional)."""
import json, os, subprocess, pathlib, shutil
url = (os.environ.get('PHOTO_URL') or '').strip()
urls = []
raw_urls = (os.environ.get('PHOTO_URLS') or '').strip()
if raw_urls:
    try:
        parsed = json.loads(raw_urls)
        if isinstance(parsed, list):
            urls = [u for u in parsed if isinstance(u, str) and u.strip()]
    except Exception:
        raise SystemExit('product_photo_urls no es JSON valido')
if not url and urls:
    url = urls[0].strip()
if not url:
    print('no photo_url, using committed product.png')
    raise SystemExit(0)
if urls:
    allowed = (
        'https://raw.githubusercontent.com/',
        'https://drive.google.com/',
        'https://gat.relvidra.workers.dev/api/videos/photos/',
    )
    for candidate in urls:
        if not candidate.startswith(allowed):
            raise SystemExit(f'URL no permitida: {candidate}')
tpl = (os.environ.get('TEMPLATE') or 'blender').strip()
cutout = True
raw_options = (os.environ.get('OPTIONS') or '').strip()
if raw_options:
    try:
        opts = json.loads(raw_options)
        photo = opts.get('photo') if isinstance(opts, dict) else None
        if isinstance(photo, dict) and photo.get('cutout') is False:
            cutout = False
    except Exception:
        pass
# download photo
pathlib.Path('img').mkdir(parents=True, exist_ok=True)
subprocess.run(['curl','-sL','-A','curl/8.0','-o','img/product.jpg',url], check=True)
pathlib.Path('templates', tpl, 'img').mkdir(parents=True, exist_ok=True)
if not cutout:
    shutil.copy2('img/product.jpg', 'img/product.png')
    shutil.copy2('img/product.jpg', pathlib.Path('templates', tpl, 'img', 'product.png'))
    print('cutout skipped; using original photo for', tpl)
    for i, extra_url in enumerate(urls[1:], start=1):
        try:
            subprocess.run(['curl','-sL','-A','curl/8.0','-o', f'img/product_extra_{i}.jpg', extra_url], check=True)
        except Exception as e:
            print('extra photo failed:', i, e)
    raise SystemExit(0)
# install rembg if needed
try:
    subprocess.run(['rembg','--version'], check=True, capture_output=True)
except Exception:
    subprocess.run(['pip','install','--quiet','rembg[cpu,cli]'], check=True)
pathlib.Path('out').mkdir(parents=True, exist_ok=True)
subprocess.run(['rembg','i','-m','u2net','-a','img/product.jpg','out/product.png'], check=True)
shutil.copy2('out/product.png', 'img/product.png')
shutil.copy2('out/product.png', pathlib.Path('templates', tpl, 'img', 'product.png'))
print('cutout done for', tpl)
# Descargar fotos adicionales (sin recorte) para rotar entre escenas.
for i, extra_url in enumerate(urls[1:], start=1):
    try:
        subprocess.run(['curl','-sL','-A','curl/8.0','-o', f'img/product_extra_{i}.jpg', extra_url], check=True)
        print('extra photo downloaded:', i)
    except Exception as e:
        print('extra photo failed:', i, e)
