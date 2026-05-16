import os
import sys
import unittest
from pathlib import Path


def _django_setup():
    backend_dir = str(Path(__file__).resolve().parents[2])
    if backend_dir not in sys.path:
        sys.path.insert(0, backend_dir)

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "ahace_backend.settings")
    import django  # type: ignore

    django.setup()


class DecompressSniffTests(unittest.TestCase):
    def test_decompress_download_sniffs_png_from_raw_bytes(self):
        _django_setup()

        from django.core.files.uploadedfile import SimpleUploadedFile  # type: ignore
        from django.test import RequestFactory  # type: ignore

        from engine.views.data_views import api_decompress_download

        # Minimal valid 1x1 PNG file (lossless), used to verify sniffing logic.
        png_1x1 = bytes.fromhex(
            "89504E470D0A1A0A"
            "0000000D49484452000000010000000108060000001F15C489"
            "0000000A49444154789C6360000000020001E221BC330000000049454E44AE426082"
        )

        rf = RequestFactory()
        up = SimpleUploadedFile("not_an_archive.ahac", png_1x1, content_type="application/octet-stream")
        req = rf.post("/api/v1/decompress-download", data={"file": up})
        resp = api_decompress_download(req)

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp["Content-Type"], "image/png")
        self.assertIn(".png", resp["Content-Disposition"])


if __name__ == "__main__":
    unittest.main()

