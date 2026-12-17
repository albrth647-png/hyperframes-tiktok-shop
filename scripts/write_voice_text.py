#!/usr/bin/env python3
"""Write voice text to voice.txt.

Reads env VOICE_TEXT. Falls back to existing voice.txt if empty.
"""
import os


def main() -> None:
    text = os.environ.get('VOICE_TEXT', '').strip()
    if not text:
        text = open('voice.txt', encoding='utf-8').read()
    with open('voice.txt', 'w', encoding='utf-8') as f:
        f.write(text)


if __name__ == '__main__':
    main()
PY