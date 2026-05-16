import json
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


class ApiCompressModesTests(unittest.TestCase):
    def test_api_compress_default_allows_raw_fallback(self):
        _django_setup()

        from django.core.files.uploadedfile import SimpleUploadedFile  # type: ignore
        from django.test import RequestFactory  # type: ignore

        from engine.views.data_views import api_compress

        rf = RequestFactory()
        up = SimpleUploadedFile(
            "rand.bin",
            os.urandom(200_000),
            content_type="application/octet-stream",
        )

        req = rf.post(
            "/api/v1/compress",
            data={
                "file": up,
                "objective": "balanced",
                "output": "json",
                "gpu": "false",
                "custom_algo": "false",
                # No must_reduce -> default is False.
            },
        )

        resp = api_compress(req)
        self.assertEqual(resp.status_code, 200)
        payload = json.loads(resp.content.decode("utf-8"))
        self.assertEqual(payload.get("codec"), "raw")
        self.assertEqual(payload.get("ratio"), 1.0)

    def test_api_compress_strict_raises_when_incompressible(self):
        _django_setup()

        from django.core.files.uploadedfile import SimpleUploadedFile  # type: ignore
        from django.test import RequestFactory  # type: ignore

        from engine.views.data_views import api_compress

        rf = RequestFactory()
        up = SimpleUploadedFile(
            "rand.bin",
            os.urandom(200_000),
            content_type="application/octet-stream",
        )

        req = rf.post(
            "/api/v1/compress",
            data={
                "file": up,
                "objective": "balanced",
                "output": "json",
                "gpu": "false",
                "custom_algo": "false",
                "must_reduce": "true",
            },
        )

        resp = api_compress(req)
        self.assertEqual(resp.status_code, 422)
        payload = json.loads(resp.content.decode("utf-8"))
        self.assertEqual(payload.get("reason"), "incompressible_lossless")


if __name__ == "__main__":
    unittest.main()

