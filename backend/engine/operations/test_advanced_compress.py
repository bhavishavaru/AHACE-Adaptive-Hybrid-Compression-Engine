import os
import unittest

from backend.engine.operations.advanced_compress import compress_advanced, decompress_advanced


class AdvancedCompressTests(unittest.TestCase):
    def test_roundtrip_compressible_text(self):
        original = b"hello world\n" * 10_000
        archive, meta, ratio, _, _ = compress_advanced(
            original,
            filename="hello.txt",
            objective="balanced",
            content_type="text/plain",
            use_gpu=False,
            custom_algo=False,
        )
        restored, _, _ = decompress_advanced(archive)
        self.assertEqual(restored, original)
        self.assertLess(len(archive), len(original))
        self.assertLess(ratio, 1.0)
        self.assertIn("codec", meta)

    def test_non_expanding_fallback_for_random_data(self):
        original = os.urandom(200_000)
        archive, meta, ratio, _, _ = compress_advanced(
            original,
            filename="rand.bin",
            objective="balanced",
            content_type="application/octet-stream",
            use_gpu=False,
            custom_algo=False,
        )
        restored, meta2, _ = decompress_advanced(archive)
        self.assertEqual(restored, original)
        self.assertEqual(meta.get("codec"), "raw")
        self.assertEqual(meta2.get("codec"), "raw")
        self.assertEqual(len(archive), len(original))
        self.assertEqual(ratio, 1.0)

    def test_strict_must_reduce_raises_on_random_data(self):
        original = os.urandom(200_000)
        with self.assertRaises(ValueError):
            compress_advanced(
                original,
                filename="rand.bin",
                objective="balanced",
                content_type="application/octet-stream",
                use_gpu=False,
                custom_algo=False,
                must_reduce=True,
            )


if __name__ == "__main__":
    unittest.main()
