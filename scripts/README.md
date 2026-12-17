# scripts/

Extraccion incremental del Python inline de `.github/workflows/render.yml`.

Objetivo: mover los bloques Python (~900 lineas) a archivos en este directorio
para facilitar pruebas, revision y reutilizacion.

## Estado

- [x] generate_voice.py (generacion de voz con edge-tts + WordBoundary)
- [x] generate_subtitles.py (ASS karaoke real)
- [x] cutout_photo.py (rembg + descarga de fotos)
- [x] prepare_composition.py (variables, beats, plantilla)
- [x] adjust_duration.py (ffprobe + 1.5s)
- [x] reencode.py (ffmpeg re-encode)
- [x] build_matrix.py (matrix de jobs)
- [ ] apply_filters.py (ffmpeg filtros, musica, sfx, marca) — pendiente

## Regla

Cada bloque se extrae en un commit independiente, verificando que el render
sigue funcionando antes de pasar al siguiente. Los scripts reciben los mismos
argumentos que el bloque inline (via env o argv) y escriben en `work/`.