"""Local batch image optimizer for product photography."""
import argparse
import csv
import io
import re
import warnings
import zipfile
from pathlib import Path, PurePosixPath
from PIL import Image, ImageOps, ImageChops

EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp', '.bmp', '.tif', '.tiff'}
MAX_INPUT = 40 * 1024 * 1024
Image.MAX_IMAGE_PIXELS = 30_000_000


def sources(path):
    if path.is_dir():
        for p in sorted(path.rglob('*')):
            if p.is_file() and not p.is_symlink() and p.suffix.lower() in EXTENSIONS:
                yield p.name, lambda p=p: read_limited(p)
    elif path.suffix.lower() == '.zip':
        with zipfile.ZipFile(path) as archive:
            for member in archive.infolist():
                name = PurePosixPath(member.filename.replace('\\', '/')).name
                if not member.is_dir() and Path(name).suffix.lower() in EXTENSIONS and not name.startswith('._'):
                    def load(member=member):
                        if member.file_size > MAX_INPUT:
                            raise ValueError('Input exceeds 40 MiB')
                        with archive.open(member) as stream:
                            return stream.read(MAX_INPUT + 1)
                    yield name, load
    elif path.is_file() and path.suffix.lower() in EXTENSIONS:
        yield path.name, lambda: read_limited(path)
    else:
        raise ValueError('Choose an image, directory or ZIP archive')


def read_limited(path):
    with path.open('rb') as f:
        return f.read(MAX_INPUT + 1)


def prepare(raw, width, height, mode):
    if len(raw) > MAX_INPUT:
        raise ValueError('Input exceeds 40 MiB')
    with warnings.catch_warnings():
        warnings.simplefilter('error', Image.DecompressionBombWarning)
        with Image.open(io.BytesIO(raw)) as source:
            if getattr(source, 'n_frames', 1) != 1:
                raise ValueError('Multi-frame images are unsupported')
            rgba = ImageOps.exif_transpose(source).convert('RGBA')
    im = Image.new('RGB', rgba.size, 'white')
    im.paste(rgba, mask=rgba.getchannel('A'))
    if mode == 'contain':
        scaled = ImageOps.contain(im, (width, height), Image.Resampling.LANCZOS)
        canvas = Image.new('RGB', (width, height), 'white')
        canvas.paste(scaled, ((width-scaled.width)//2, (height-scaled.height)//2))
        return canvas
    center = (0.5, 0.5)
    if mode == 'smart':
        # Estimate foreground on relatively uniform backgrounds; no person detector.
        thumb = im.copy()
        thumb.thumbnail((256, 256))
        bg = thumb.getpixel((0, 0))
        corners = [thumb.getpixel(p) for p in [(thumb.width-1,0),(0,thumb.height-1),(thumb.width-1,thumb.height-1)]]
        if all(max(abs(a-b) for a,b in zip(bg,c)) < 35 for c in corners):
            diff = ImageChops.difference(thumb, Image.new('RGB', thumb.size, bg)).convert('L')
            bbox = diff.point(lambda x: 255 if x > 28 else 0).getbbox()
            if bbox:
                cx = (bbox[0]+bbox[2])/2/thumb.width
                cy = (bbox[1]+bbox[3])/2/thumb.height
                # ImageOps.fit centering controls position within the discarded strip.
                w,h = im.size
                cropw,croph = min(w,h*width/height),min(h,w*height/width)
                center = (max(0,min(1,(cx*w-cropw/2)/(w-cropw))) if w-cropw>1e-6 else .5,
                          max(0,min(1,(cy*h-croph/2)/(h-croph))) if h-croph>1e-6 else .5)
    return ImageOps.fit(im, (width,height), Image.Resampling.LANCZOS, centering=center)


def encode(im, fmt, max_bytes):
    for quality in range(95, 19, -5):
        stream = io.BytesIO()
        options = {'quality': quality}
        if fmt == 'JPEG':
            options.update(optimize=True, progressive=True)
        else:
            options.update(method=4)
        im.save(stream, fmt, **options)
        data = stream.getvalue()
        if len(data) < max_bytes:
            return data, quality
    raise ValueError('Cannot reach size limit at fixed dimensions (minimum quality 20)')


def safe_name(name):
    stem = re.sub(r'\s+', '', Path(name).stem)
    stem = re.sub(r'[^\w.-]', '_', stem, flags=re.UNICODE).strip('. ')[:100]
    if not stem or stem.upper().split('.')[0] in {'CON','PRN','AUX','NUL',*(f'COM{i}' for i in range(1,10)),*(f'LPT{i}' for i in range(1,10))}:
        stem = 'image_' + stem
    return stem


def run(source, output, width=900, height=1350, fmt='JPEG', max_kb=200, mode='contain'):
    source, output = Path(source).resolve(), Path(output).resolve()
    if not (1 <= width <= 4000 and 1 <= height <= 4000 and 1 <= max_kb <= 20000):
        raise ValueError('Dimensions must be 1–4000 and size limit 1–20000 KB')
    if fmt not in ('JPEG','WEBP') or mode not in ('contain','cover','smart'):
        raise ValueError('Invalid format or crop mode')
    if source == output or (source.is_dir() and source in output.parents):
        raise ValueError('Output must be outside input directory')
    if not source.exists():
        raise ValueError('Input does not exist')
    output.mkdir(parents=True, exist_ok=True)
    if any(output.iterdir()):
        raise ValueError('Choose an empty output directory to avoid overwrites')
    used = set()
    rows = []
    for name, load in sources(source):
        row = {'input': name, 'output': '', 'bytes': '', 'quality': '', 'status': 'error', 'detail': ''}
        try:
            raw = load()
            im = prepare(raw,width,height,mode)
            data,q = encode(im,fmt,max_kb*1000)
            stem = safe_name(name)
            ext = '.jpg' if fmt == 'JPEG' else '.webp'
            target = stem+ext
            n = 2
            while target.casefold() in used:
                target = f'{stem}_{n}{ext}'; n += 1
            used.add(target.casefold())
            with (output/target).open('xb') as f:
                f.write(data)
            row.update(output=target,bytes=len(data),quality=q,status='ok')
        except Exception as exc:
            row['detail'] = str(exc)
        rows.append(row)
    # Prevent formula interpretation in spreadsheet viewers.
    def cell(v):
        return "'"+v if isinstance(v,str) and v.startswith(('=','+','-','@','\t','\r','\n')) else v
    with (output/'report.csv').open('x',encoding='utf-8-sig',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=['input','output','bytes','quality','status','detail'])
        writer.writeheader()
        writer.writerows({k:cell(v) for k,v in row.items()} for row in rows)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--width',type=int,default=900)
    parser.add_argument('--height',type=int,default=1350)
    parser.add_argument('--format',choices=['jpeg','webp'],default='jpeg')
    parser.add_argument('--max-kb',type=int,default=200)
    parser.add_argument('--mode',choices=['contain','cover','smart'],default='contain')
    args=parser.parse_args()
    try:
        rows=run(args.source,args.output,args.width,args.height,args.format.upper(),args.max_kb,args.mode)
    except (OSError,ValueError,zipfile.BadZipFile) as exc:
        parser.exit(2,f'Error: {exc}\n')
    ok=sum(row['status']=='ok' for row in rows)
    print(f'{ok}/{len(rows)} successful. See report.csv.')
    return 0 if rows and ok==len(rows) else 1

if __name__=='__main__':
    raise SystemExit(main())
