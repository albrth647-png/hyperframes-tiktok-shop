#!/usr/bin/env python3
"""Build matrix."""
import json, os
raw = (os.environ.get('JOBS') or '').strip()
items = []
if raw:
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, list):
            items = [x for x in parsed if isinstance(x, dict)]
    except Exception:
        items = []
single = {
    'video_id': os.environ.get('VIDEO_ID') or '',
    'voice_text': os.environ.get('VOICE_TEXT') or '',
    'product_name': os.environ.get('PRODUCT_NAME') or '',
    'product_price': os.environ.get('PRODUCT_PRICE') or '',
    'template': os.environ.get('TEMPLATE') or 'blender',
    'duration': os.environ.get('DURATION') or '12',
    'photo_url': os.environ.get('PHOTO_URL') or '',
    'product_description': os.environ.get('PRODUCT_DESCRIPTION') or '',
    'product_benefits': os.environ.get('PRODUCT_BENEFITS') or '',
    'product_photo_urls': os.environ.get('PRODUCT_PHOTO_URLS') or '',
    'style': os.environ.get('STYLE') or '',
    'music': os.environ.get('MUSIC') or '',
    'srt_text': os.environ.get('SRT_TEXT') or '',
    'options': os.environ.get('OPTIONS') or '',
}
if not items:
    items = [single]
items = items[:10]
defaults = single
clean = []
for it in items:
    merged = dict(defaults)
    for key, value in it.items():
        if value is not None and value != '':
            merged[key] = value
    clean.append({
        'video_id': str(merged.get('video_id') or ''),
        'voice_text': str(merged.get('voice_text') or ''),
        'product_name': str(merged.get('product_name') or ''),
        'product_price': str(merged.get('product_price') or ''),
        'template': str(merged.get('template') or 'blender'),
        'duration': str(merged.get('duration') or '12'),
        'photo_url': str(merged.get('photo_url') or ''),
        'product_description': str(merged.get('product_description') or ''),
        'product_benefits': str(merged.get('product_benefits') or ''),
        'product_photo_urls': str(merged.get('product_photo_urls') or ''),
        'style': str(merged.get('style') or ''),
        'music': str(merged.get('music') or ''),
        'srt_text': str(merged.get('srt_text') or ''),
        'options': str(merged.get('options') or ''),
    })
with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as f:
    f.write('matrix=' + json.dumps({'include': clean}) + '\n')
