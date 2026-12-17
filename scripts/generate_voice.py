#!/usr/bin/env python3
"""Generate voice (edge-tts) and WordBoundary JSON.

Reads:
  work/render_config.json (optional: voice.enabled, voice.voice, voice.rate_str, voice.pitch_str)
  voice.txt
Writes:
  work/voice.mp3
  work/word_boundaries.json
"""
import asyncio
import json
import pathlib
import sys

import edge_tts


def main() -> None:
    cfg = {}
    cfg_path = pathlib.Path('work/render_config.json')
    if cfg_path.exists():
        cfg = json.loads(cfg_path.read_text(encoding='utf-8'))

    voice_cfg = cfg.get('voice') or {}
    if voice_cfg.get('enabled') is False:
        print('voice disabled; skipping generation')
        return

    text = pathlib.Path('voice.txt').read_text(encoding='utf-8')
    voice_name = voice_cfg.get('voice') or 'es-AR-TomasNeural'
    rate = voice_cfg.get('rate_str') or '+0%'
    pitch = voice_cfg.get('pitch_str') or '+0Hz'

    async def run() -> None:
        c = edge_tts.Communicate(text, voice_name, rate=rate, pitch=pitch)
        boundaries = []
        with open('work/voice.mp3', 'wb') as f:
            async for chunk in c.stream():
                if chunk['type'] == 'audio':
                    f.write(chunk['data'])
                elif chunk['type'] == 'WordBoundary':
                    boundaries.append({
                        'text': chunk.get('text', ''),
                        'offset': chunk.get('offset', 0) / 10000000.0,
                        'duration': chunk.get('duration', 0) / 10000000.0,
                    })
        pathlib.Path('work/word_boundaries.json').write_text(
            json.dumps(boundaries, ensure_ascii=False), encoding='utf-8')

    asyncio.run(run())


if __name__ == '__main__':
    main()
PY