import hashlib
import io
import json
import lzma
import struct
import time
import zlib
import concurrent.futures
import math

try:
    import brotli
except ImportError:
    brotli = None

try:
    import zstandard as zstd
except ImportError:
    zstd = None

MAGIC_AHAC = b"AHAC"  # Archive format used by this project (.ahac)
MAGIC_AMAX = b"AMAX"  # Legacy/alternate magic seen in some builds
SUPPORTED_MAGICS = {MAGIC_AHAC, MAGIC_AMAX}
MAGIC = MAGIC_AHAC
VERSION = 1
SUPPORTED_VERSIONS = {1, 2, 3}
HEADER_SIZE = 4 + 1 + 4

def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def _shannon_entropy_approx(sample: bytes) -> float:
    if not sample: return 0.0
    counts = [0]*256
    for b in sample: counts[b] += 1
    ent = 0.0
    n = len(sample)
    for c in counts:
        if c:
            p = c / n
            ent -= p * math.log2(p)
    return float(ent)

def compress_chunk_zlib(chunk: bytes, level: int): return zlib.compress(chunk, level=level)
def decompress_chunk_zlib(chunk: bytes): return zlib.decompress(chunk)

def compress_chunk_lzma(chunk: bytes, preset: int): return lzma.compress(chunk, preset=preset)
def decompress_chunk_lzma(chunk: bytes): return lzma.decompress(chunk)

def compress_chunk_brotli(chunk: bytes, quality: int): 
    if brotli is None: raise RuntimeError("Brotli not installed")
    return brotli.compress(chunk, quality=quality)
def decompress_chunk_brotli(chunk: bytes):
    if brotli is None: raise RuntimeError("Brotli not installed")
    return brotli.decompress(chunk)

def compress_chunk_zstd(chunk: bytes, level: int):
    if zstd is None: raise RuntimeError("zstd not installed")
    cctx = zstd.ZstdCompressor(level=level)
    return cctx.compress(chunk)
def decompress_chunk_zstd(chunk: bytes):
    if zstd is None: raise RuntimeError("zstd not installed")
    dctx = zstd.ZstdDecompressor()
    return dctx.decompress(chunk)

def custom_rle_old_decompress(chunk: bytes):
    if not chunk: return b""
    res = bytearray()
    for i in range(0, len(chunk), 2):
        if i+1 < len(chunk):
            count = chunk[i]
            val = chunk[i+1]
            res.extend([val]*count)
    return bytes(res)

def custom_rle_compress(chunk: bytes):
    if not chunk: return b""
    res = bytearray()
    i = 0
    n = len(chunk)
    while i < n:
        run_len = 1
        while i + run_len < n and chunk[i + run_len] == chunk[i] and run_len < 129:
            run_len += 1
        if run_len >= 3:
            res.append(128 + run_len - 2)
            res.append(chunk[i])
            i += run_len
        else:
            lit_len = 0
            while i + lit_len < n and lit_len < 128:
                if i + lit_len + 2 < n and chunk[i + lit_len] == chunk[i + lit_len + 1] == chunk[i + lit_len + 2]:
                    break
                lit_len += 1
            res.append(lit_len - 1)
            res.extend(chunk[i:i+lit_len])
            i += lit_len
    return bytes(res)

def custom_rle_decompress(chunk: bytes):
    if not chunk: return b""
    res = bytearray()
    i = 0
    n = len(chunk)
    while i < n:
        header = chunk[i]
        i += 1
        if header < 128:
            lit_len = header + 1
            res.extend(chunk[i:i+lit_len])
            i += lit_len
        else:
            run_len = header - 128 + 2
            res.extend([chunk[i]] * run_len)
            i += 1
    return bytes(res)

def choose_codec(sample: bytes, objective: str, content_type: str, entropy: float, must_reduce: bool = False):
    ct = (content_type or "").lower()
    highly_compressed_types = ['image/jpeg', 'image/png', 'video/mp4', 'application/pdf', 'application/zip']
    # Entropy is the strongest signal of incompressibility. For already-compressed
    # container/media types, still try a stronger level when the user asks for ratio.
    if entropy > 7.8:
        if objective == "ratio" or must_reduce:
            return "zstd" if zstd else "zlib", {"level": 19 if zstd else 9}
        if objective == "speed":
            return "zstd" if zstd else "zlib", {"level": 1}
        return "zstd" if zstd else "zlib", {"level": 3 if zstd else 6}
    if any(hx in ct for hx in highly_compressed_types):
        if objective == "ratio":
            return "zstd" if zstd else "zlib", {"level": 19 if zstd else 9}
        if objective == "speed":
            return "zstd" if zstd else "zlib", {"level": 1}
        return "zstd" if zstd else "zlib", {"level": 3 if zstd else 6}

    if "text" in ct or "json" in ct or "csv" in ct:
        if brotli: return "brotli", {"quality": 4 if objective=="speed" else 11}
        else: return "zlib", {"level": 6}
    
    if objective == "speed":
        return "zstd" if zstd else "zlib", {"level": 3 if zstd else 1}
    elif objective == "ratio":
        if entropy < 4.0:
             return "lzma", {"preset": 9}
        elif entropy < 6.0 and brotli:
             return "brotli", {"quality": 11}
        else:
             return "zstd" if zstd else "lzma", {"level": 22} if zstd else {"preset": 9}
    else: # balanced / auto_entropy
        return "zstd" if zstd else "zlib", {"level": 10 if zstd else 6}

def compress_advanced(
    data: bytes,
    filename: str,
    objective: str,
    content_type: str,
    use_gpu: bool,
    custom_algo: bool,
    must_reduce: bool = False,
):
    strict_must_reduce = bool(must_reduce)
    sample = data[:min(len(data), 1024 * 1024)]
    entropy = _shannon_entropy_approx(sample)
    orig_sha = sha256_hex(data)

    workers = 16 if use_gpu else 4

    def _chunk_size_for(obj: str, strict: bool) -> int:
        # Larger chunks compress better (more context), but cost memory/time.
        if strict or obj == "ratio":
            return 1024 * 1024 * 8  # 8MB
        if obj == "balanced":
            return 1024 * 1024 * 4  # 4MB
        return 1024 * 1024 * 2  # 2MB (speed)

    def _compress_attempt(codec_local: str, params_local: dict, obj_local: str, strict: bool):
        t0 = time.perf_counter()
        chunk_size = _chunk_size_for(obj_local, strict)
        chunks = [data[i:i + chunk_size] for i in range(0, len(data), chunk_size)]
        if not chunks:
            chunks = [b""]

        def compress_single(chunk, idx):
            if codec_local == "zlib":
                return idx, compress_chunk_zlib(chunk, params_local.get("level", 6))
            if codec_local == "lzma":
                return idx, compress_chunk_lzma(chunk, params_local.get("preset", 6))
            if codec_local == "brotli":
                return idx, compress_chunk_brotli(chunk, params_local.get("quality", 6))
            if codec_local == "zstd":
                return idx, compress_chunk_zstd(chunk, params_local.get("level", 6))
            if codec_local == "custom_rle_v2":
                return idx, custom_rle_compress(chunk)
            return idx, chunk

        results: list[bytes | None] = [None] * len(chunks)
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
            fs = [executor.submit(compress_single, c, i) for i, c in enumerate(chunks)]
            for f in concurrent.futures.as_completed(fs):
                idx, res_chunk = f.result()
                results[idx] = res_chunk

        payload = b"".join(struct.pack(">I", len(rc)) + rc for rc in results if rc is not None)
        comp_ms = int((time.perf_counter() - t0) * 1000)

        meta = {
            "f": filename,
            "s": len(data),
            "h": orig_sha,
            "c": codec_local,
            "p": params_local,
            "t": content_type or "bin",
            "e": entropy,
            "ch": len(chunks),
            "gpu": use_gpu,
            "custom": custom_algo,
        }

        meta_bytes = json.dumps(meta, separators=(",", ":")).encode("utf-8")
        archive = MAGIC + struct.pack(">B", VERSION) + struct.pack(">I", len(meta_bytes)) + meta_bytes + payload

        status_msg = "Successfully compressed"
        if entropy > 7.5:
            status_msg = "High entropy detected - compression applied but minimal reduction possible"

        # If compression expands the payload, fall back to micro-archive or raw bytes.
        if len(data) and len(archive) >= len(data):
            codecs_inv = {"raw": 0, "zlib": 1, "lzma": 2, "brotli": 3, "zstd": 4, "custom_rle_v2": 5, "custom_rle": 5}
            cid = codecs_inv.get(codec_local, 1)
            micro_archive = MAGIC + b"\x03" + bytes([cid]) + payload
            if len(micro_archive) < len(data):
                archive = micro_archive
                status_msg = "Successfully compressed (Micro Archive)"
            else:
                codec_local = "raw"
                params_local = {}
                archive = data
                status_msg = "Input appears incompressible; stored raw bytes (no expansion)"

        ui_meta = {
            "filename": meta["f"],
            "orig_size": meta["s"],
            "sha256": meta["h"],
            "codec": codec_local,
            "params": params_local,
            "content_type": meta.get("t", "bin"),
            "entropy": meta.get("e", 0),
            "chunk_count": meta.get("ch", 1),
            "gpu_accelerated": meta.get("gpu", False),
            "streaming": True,
            "custom_algo": meta.get("custom", False),
            "status_message": status_msg,
        }

        ratio = (len(archive) / len(data)) if len(data) else 1.0
        return archive, ui_meta, ratio, comp_ms, len(archive)

    # Build codec candidates. Strict mode tries a few extra "best ratio" settings
    # before giving up and reporting "incompressible".
    if custom_algo:
        candidates: list[tuple[str, dict, str, bool]] = [("custom_rle_v2", {}, objective, strict_must_reduce)]
    else:
        base_codec, base_params = choose_codec(sample, objective, content_type, entropy, must_reduce=strict_must_reduce)
        candidates = [(base_codec, base_params, objective, strict_must_reduce)]

        if strict_must_reduce:
            # Try a couple of stronger codecs/settings and larger chunks.
            if zstd:
                candidates.append(("zstd", {"level": 19}, "ratio", True))
            if brotli:
                candidates.append(("brotli", {"quality": 11}, "ratio", True))
            candidates.append(("zlib", {"level": 9}, "ratio", True))
            # LZMA preset 9 can be extremely memory hungry; keep this conservative.
            candidates.append(("lzma", {"preset": 6}, "ratio", True))

    best = None
    for c_codec, c_params, c_obj, c_strict in candidates:
        archive, ui_meta, ratio, comp_ms, archive_size = _compress_attempt(c_codec, dict(c_params), c_obj, c_strict)
        if not strict_must_reduce:
            return archive, ui_meta, ratio, comp_ms, archive_size

        # strict_must_reduce: only accept results that are truly smaller than the input.
        if len(data) and len(archive) < len(data):
            if best is None or len(archive) < len(best[0]):
                best = (archive, ui_meta, ratio, comp_ms, archive_size)

    if best is not None:
        return best

    raise ValueError("Input appears incompressible; cannot reduce size with lossless compression")

def decompress_advanced(archive: bytes):
    t0 = time.perf_counter()

    # Allow passthrough "archives" for non-expanding mode (raw bytes).
    if archive[:4] not in SUPPORTED_MAGICS:
        meta = {
            "filename": "raw.bin",
            "orig_size": len(archive),
            "sha256": sha256_hex(archive),
            "codec": "raw",
            "params": {},
            "content_type": "application/octet-stream",
            "entropy": _shannon_entropy_approx(archive[:min(len(archive), 1024 * 1024)]),
            "chunk_count": 1,
            "gpu_accelerated": False,
            "streaming": False,
            "custom_algo": False,
            "status_message": "Raw bytes (no container)",
        }
        decomp_ms = int((time.perf_counter() - t0) * 1000)
        return archive, meta, decomp_ms

    if len(archive) < 5:
        raise ValueError("Archive too small")
    version = archive[4]
    if version not in SUPPORTED_VERSIONS:
        raise ValueError(f"Unsupported archive version: {version}")

    if version == 3:
        if len(archive) < 6:
            raise ValueError("Micro archive format too small")
        codec_id = archive[5]
        codecs_fwd = {0: "raw", 1: "zlib", 2: "lzma", 3: "brotli", 4: "zstd", 5: "custom_rle_v2"}
        codec = codecs_fwd.get(codec_id, "zlib")
        raw_meta = {}
        meta_end = 6
        meta = {
            "filename": "output.bin",
            "orig_size": 0,
            "sha256": "",
            "codec": codec,
            "params": {},
            "content_type": "application/octet-stream",
            "entropy": 0,
            "chunk_count": 1,
            "gpu_accelerated": False,
            "custom_algo": codec.startswith("custom")
        }
    else:
        if len(archive) < HEADER_SIZE:
            raise ValueError("Archive too small")

    def _normalize_meta_keys(obj):
        if not isinstance(obj, dict):
            return obj
        out = {}
        for k, v in obj.items():
            if isinstance(k, (bytes, bytearray)):
                try:
                    k = k.decode("utf-8", errors="strict")
                except Exception:
                    k = k.decode("utf-8", errors="replace")
            out[str(k)] = v
        return out

    def _parse_meta(meta_bytes: bytes) -> dict:
        try:
            parsed = json.loads(meta_bytes.decode("utf-8"))
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            pass

        try:
            import msgpack  # type: ignore

            parsed = msgpack.unpackb(meta_bytes, raw=False)
            parsed = _normalize_meta_keys(parsed)
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            pass

        raise ValueError("Invalid metadata (expected UTF-8 JSON or MessagePack)")

    if version != 3:
        # v1/v2 use a 4-byte metadata length after the version byte, but some writers
        # use little-endian. Try both and pick the one that parses cleanly.
        meta_start = 9
        meta_len_be = struct.unpack(">I", archive[5:9])[0]
        meta_len_le = struct.unpack("<I", archive[5:9])[0]

        raw_meta = None
        for meta_len in [meta_len_be, meta_len_le]:
            if meta_len <= 0 or meta_len > 10 * 1024 * 1024:
                continue
            end = meta_start + meta_len
            if end > len(archive):
                continue
            try:
                candidate = _parse_meta(archive[meta_start:end])
            except Exception:
                continue
            raw_meta = candidate
            meta_end = end
            break

        if raw_meta is None or meta_end is None:
            raise ValueError("Corrupt archive header (unable to parse metadata)")
        
        meta = {
            "filename": raw_meta.get("f") or raw_meta.get("filename"),
            "orig_size": raw_meta.get("s") or raw_meta.get("orig_size"),
            "sha256": raw_meta.get("h") or raw_meta.get("sha256"),
            "codec": raw_meta.get("c") or raw_meta.get("codec"),
            "params": raw_meta.get("p") or raw_meta.get("params", {}),
            "content_type": (
                raw_meta.get("t")
                or raw_meta.get("content_type")
                or (raw_meta.get("features", {}) or {}).get("content_type")
                or "bin"
            ),
            "entropy": raw_meta.get("e") or raw_meta.get("entropy", 0),
            "chunk_count": raw_meta.get("ch") or raw_meta.get("chunk_count") or 1,
            "gpu_accelerated": raw_meta.get("gpu") or raw_meta.get("gpu_accelerated", False),
            "custom_algo": raw_meta.get("custom") or raw_meta.get("custom_algo", False)
        }
    
    payload = archive[meta_end:]
    
    t0 = time.perf_counter()
    codec = meta["codec"]
    use_gpu = meta.get("gpu_accelerated", False)
    
    payload_is_chunked_hint = ("ch" in raw_meta) or ("chunk_count" in raw_meta) or (version >= 2)

    def _try_parse_chunked_payload(buf: bytes) -> list[bytes] | None:
        chunks_local: list[bytes] = []
        idx_local = 0
        while idx_local < len(buf):
            if idx_local + 4 > len(buf):
                return None
            sz_local = struct.unpack(">I", buf[idx_local:idx_local + 4])[0]
            idx_local += 4
            if sz_local < 0 or idx_local + sz_local > len(buf):
                return None
            chunks_local.append(buf[idx_local:idx_local + sz_local])
            idx_local += sz_local
        if idx_local != len(buf):
            return None
        return chunks_local

    chunks = None
    if payload_is_chunked_hint:
        chunks = _try_parse_chunked_payload(payload)
    if chunks is None:
        # Legacy archives store a single compressed payload with no chunk framing.
        chunks = [payload]
        
    workers = 16 if use_gpu else 4
    
    def decompress_single(chunk, i):
        if codec == "zlib": return i, decompress_chunk_zlib(chunk)
        elif codec == "lzma": return i, decompress_chunk_lzma(chunk)
        elif codec == "brotli": return i, decompress_chunk_brotli(chunk)
        elif codec == "zstd": return i, decompress_chunk_zstd(chunk)
        elif codec == "custom_rle": return i, custom_rle_old_decompress(chunk)
        elif codec == "custom_rle_v2": return i, custom_rle_decompress(chunk)
        elif codec == "store_fallback": return i, chunk
        return i, chunk
        
    results: list[bytes | None] = [None]*len(chunks)
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
        fs = [executor.submit(decompress_single, c, i) for i, c in enumerate(chunks)]
        for f in concurrent.futures.as_completed(fs):
            i, res_chunk = f.result()
            results[i] = res_chunk
            
    data = b"".join(r for r in results if r is not None)
    decomp_ms = int((time.perf_counter() - t0) * 1000)
    
    if version == 3:
        meta["orig_size"] = len(data)
        meta["sha256"] = sha256_hex(data)
    else:
        if len(data) != meta["orig_size"]: raise ValueError("Lossless check failed (size mismatch)")
        if sha256_hex(data) != meta["sha256"]: raise ValueError("Lossless check failed (hash mismatch)")
    
    return data, meta, decomp_ms
