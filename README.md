# Ecommerce Image Optimizer

A lightweight, local Python utility for preparing consistent product photography in bulk. No API keys, cloud uploads or account required.

## Features

- Accepts a single image, a folder (including subfolders), or a ZIP archive.
- Produces fixed-size JPEG or WebP images (default: 900 × 1350 pixels).
- Targets a strict file size below 200 KB by default (decimal KB); unsuccessful images are reported, not silently resized or written above the limit.
- Three framing modes: `contain` (white padding, preserves whole image), `cover` (center crop), `smart` (foreground-based crop on uniform backgrounds, otherwise center crop).
- Corrects EXIF orientation, flattens transparency onto white, removes whitespace in filenames and avoids name collisions.
- Creates a CSV report; leaves source files unchanged. Output files omit source metadata.

## Quick start

Python 3.10 or newer is required. From this repository's directory:

```sh
python -m pip install -r requirements.txt
python optimizer.py photos.zip optimized
python optimizer.py photos optimized-webp --format webp --mode smart --max-kb 200
```

On Windows, use `py` instead of `python` if necessary. The output directory must be empty and outside the source directory. A desktop UI is also available with `python gui.py` (requires Tkinter, included in most Windows Python installations).

| Option | Default | Meaning |
| --- | --- | --- |
| `--width` | 900 | Output width |
| `--height` | 1350 | Output height |
| `--format` | jpeg | jpeg or webp |
| `--max-kb` | 200 | Strict upper size threshold |
| `--mode` | contain | contain, cover or smart |

## Limitations

This initial release uses a heuristic, not AI or face/body detection. Cropping can cut off parts of a product or model; use `contain` when preservation matters and inspect results. Color-managed ICC conversion is not implemented. Animated/multi-frame images, RAR archives and RAW camera files are not supported. Inputs above 40 MiB or 30 megapixels are rejected. ZIP images are read without extracting paths; only process trusted files. Highly detailed images may fail the target size. No images are sent to a server by this tool.

## Tests

```sh
python -m unittest discover -s tests -v
```

## Contributing

Bug reports and contributions are welcome. Include a reproducible example without private customer or product data, expected behavior, and Python/Pillow versions. New code should include relevant tests.

## License

MIT (see LICENSE).

## Türkçe

Ürün fotoğraflarını topluca yeniden boyutlandırmak, kırpmak ve sıkıştırmak için yerel bir Python aracıdır. Varsayılan çıktı 900 × 1350 piksel, JPEG ve 200 KB altıdır. `contain` görüntüyü kesmeden beyaz boşluk ekler; `cover` merkezden kırpar; `smart` düz arka planlarda ön planı tahmin eder. Yapay zekâ ile model algılama yapmaz. Çıktı klasörü boş olmalıdır. Kaynaklar değiştirilmez. `python gui.py` ile masaüstü arayüzünü açabilirsiniz. Hatalar `report.csv` dosyasında gösterilir.
