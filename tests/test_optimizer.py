import io
import tempfile
import unittest
import zipfile
from pathlib import Path
from PIL import Image, ImageDraw
from optimizer import run, prepare, encode


class OptimizerTests(unittest.TestCase):
    def raw(self):
        im = Image.new('RGB', (300, 180), 'white')
        ImageDraw.Draw(im).rectangle(
            (25, 20, 95, 160), fill='blue'
        )
        b = io.BytesIO()
        im.save(b, 'PNG')
        return b.getvalue()

    def test_dimensions(self):
        for mode in ('contain', 'cover', 'smart'):
            self.assertEqual(
                prepare(self.raw(), 90, 135, mode).size,
                (90, 135)
            )

    def test_formats_and_size(self):
        for fmt in ('JPEG', 'WEBP'):
            data, q = encode(
                prepare(self.raw(), 900, 1350, 'contain'),
                fmt, 200000
            )
            self.assertLess(len(data), 200000)
            with Image.open(io.BytesIO(data)) as im:
                self.assertEqual(im.format, fmt)

    def test_zip_collision_and_bad_image(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            z = p / 'input.zip'
            with zipfile.ZipFile(z, 'w') as f:
                f.writestr('../6334 K.png', self.raw())
                f.writestr('other/6334K.png', self.raw())
                f.writestr('broken.png', b'bad')

            rows = run(z, p / 'out', 90, 135)
            self.assertEqual(
                [r['status'] for r in rows],
                ['ok', 'ok', 'error']
            )
            self.assertTrue((p / 'out' / '6334K.jpg').exists())
            self.assertTrue((p / 'out' / '6334K_2.jpg').exists())
            self.assertFalse((p / '6334K.jpg').exists())
            self.assertTrue((p / 'out' / 'report.csv').exists())

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            f = p / 'image.png'
            f.write_bytes(self.raw())
            out = p / 'out'
            out.mkdir()
            (out / 'old').touch()
            with self.assertRaises(ValueError):
                run(f, out)

    def test_impossible_size(self):
        with self.assertRaises(ValueError):
            encode(
                prepare(self.raw(), 900, 1350, 'contain'),
                'JPEG', 1
            )


if __name__ == '__main__':
    unittest.main()
