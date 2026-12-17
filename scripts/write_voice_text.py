#!/usr/bin/env python3
"""Write voice text to voice.txt."""
import os


def main() -> None:
    text = os.environ.get('VOICE_TEXT', '').strip()
    if not text:
        try:
            text = open('voice.txt', encoding='utf-8').read()
        except FileNotFoundError:
            text = 'Producto de calidad. Compra ahora.'
    if not text.strip():
        text = 'Producto de calidad. Compra ahora.'
    with open('voice.txt', 'w', encoding='utf-8') as f:
        f.write(text)
    print('voice.txt written:', len(text), 'chars')


if __name__ == '__main__':
    main()
