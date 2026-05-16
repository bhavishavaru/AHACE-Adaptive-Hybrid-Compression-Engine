import base64
import io
import json
import os

from django.conf import settings
from django.http import FileResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt

from engine.operations.advanced_compress import compress_advanced, decompress_advanced
from engine.operations.data_operations import (
    get_run,
    list_run_events,
    list_runs,
    sp_add_run_event,
    sp_create_run,
    sp_get_or_create_file,
)

def _sniff_content_type_and_ext(data: bytes) -> tuple[str | None, str | None]:
    if not data:
        return None, None

    # PNG
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png", ".png"
    # JPEG
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg", ".jpg"
    # GIF
    if data.startswith(b"GIF87a") or data.startswith(b"GIF89a"):
        return "image/gif", ".gif"
    # WEBP (RIFF....WEBP)
    if len(data) >= 12 and data[0:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp", ".webp"
    # BMP
    if data.startswith(b"BM"):
        return "image/bmp", ".bmp"
    # PDF
    if data.startswith(b"%PDF-"):
        return "application/pdf", ".pdf"
    # ZIP
    if data.startswith(b"PK\x03\x04") or data.startswith(b"PK\x05\x06") or data.startswith(b"PK\x07\x08"):
        return "application/zip", ".zip"
    # MP4 (....ftyp)
    if len(data) >= 12 and data[4:8] == b"ftyp":
        return "video/mp4", ".mp4"

    return None, None


# ==========================================================
# Ensure archive storage directory exists
# ==========================================================
def _ensure_storage():
    os.makedirs(settings.ARCHIVES_DIR, exist_ok=True)


# ==========================================================
# COMPRESS (ENCODE)
# ==========================================================
@csrf_exempt
def api_compress(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    up = request.FILES.get("file")
    if not up:
        return JsonResponse({"error": "file is required"}, status=400)

    objective = request.POST.get("objective", "balanced")
    output = (request.POST.get("output") or "json").lower()

    use_gpu = request.POST.get("gpu", "false").lower() == "true"
    custom_algo = request.POST.get("custom_algo", "false").lower() == "true"
    # Strict mode: require archive bytes to be smaller than input bytes.
    # Note: some files are already-compressed/high-entropy and cannot be reduced
    # further with lossless compression (JPEG/PNG/PDF/MP4/ZIP, encrypted, random).
    # Default OFF: lossless compression cannot guarantee a smaller artifact for all inputs.
    # If a file is incompressible and must_reduce=true, the API will return 422.
    must_reduce = request.POST.get("must_reduce", "false").lower() == "true"

    _ensure_storage()

    original_bytes = up.read()

    try:
        archive_bytes, meta, ratio, comp_ms, archive_size_bytes = compress_advanced(
            original_bytes,
            up.name,
            objective,
            content_type=up.content_type,
            use_gpu=use_gpu,
            custom_algo=custom_algo,
            must_reduce=must_reduce,
        )
    except Exception as e:
        msg = str(e)
        if must_reduce and "cannot reduce size with lossless compression" in msg.lower():
            return JsonResponse(
                {
                    "error": msg,
                    "reason": "incompressible_lossless",
                    "can_fallback_raw": True,
                    "suggestion": "Disable strict mode to allow a safe no-expansion fallback (raw bytes).",
                },
                status=422,
            )
        return JsonResponse({"error": msg}, status=400)

    file_id = sp_get_or_create_file(
        meta["sha256"],
        meta["filename"],
        len(original_bytes),
        up.content_type,
    )

    archive_name = f'{meta["sha256"]}.ahac'
    archive_path = str(settings.ARCHIVES_DIR / archive_name)

    with open(archive_path, "wb") as f:
        f.write(archive_bytes)

    run_id = sp_create_run(
        file_id=file_id,
        objective=objective,
        codec=meta["codec"],
        params=meta,
        orig_size_bytes=len(original_bytes),
        archive_size_bytes=archive_size_bytes,
        ratio=ratio,
        comp_ms=comp_ms,
        archive_path=archive_path,
        status="done",
    )

    sp_add_run_event(run_id, "compress", f'codec={meta["codec"]}')
    sp_add_run_event(run_id, "write", "Archive saved to disk")

    if output == "binary":
        response = FileResponse(
            open(archive_path, "rb"),
            as_attachment=True,
            filename=archive_name,
            content_type="application/octet-stream",
        )
        response["X-Compression-Run-Id"] = str(run_id)

        meta_header = {
            "run_id": run_id,
            "codec": meta["codec"],
            "ratio": ratio,
            "comp_ms": comp_ms,
            "lossless_proof": {"sha256": meta["sha256"], "orig_size": meta["orig_size"]},
            "features": {"entropy": meta["entropy"], "content_type": meta["content_type"]},
            "chunk_count": meta["chunk_count"],
            "gpu_accelerated": meta["gpu_accelerated"],
            "streaming": meta["streaming"],
            "filename": meta["filename"],
            "status_message": meta.get("status_message"),
            "downloaded": True,
            "archive_size_bytes": archive_size_bytes,
            "download_url": f"/api/v1/download/{run_id}",
        }
        response["X-AHACE-Metadata"] = json.dumps(meta_header)
        response["Access-Control-Expose-Headers"] = "X-AHACE-Metadata, X-Compression-Run-Id"
        return response

    if output == "base64":
        archive_b64 = base64.b64encode(archive_bytes).decode("ascii")
        return JsonResponse(
            {
                "run_id": run_id,
                "codec": meta["codec"],
                "ratio": ratio,
                "comp_ms": comp_ms,
                "lossless_proof": {"sha256": meta["sha256"], "orig_size": meta["orig_size"]},
                "features": {"entropy": meta["entropy"], "content_type": meta["content_type"]},
                "chunk_count": meta["chunk_count"],
                "gpu_accelerated": meta["gpu_accelerated"],
                "streaming": meta["streaming"],
                "filename": meta["filename"],
                "download_url": f"/api/v1/download/{run_id}",
                "archive_size_bytes": archive_size_bytes,
                "archive_b64": archive_b64,
            }
        )

    # JSON output: return a JSON-wrappable archive (base64) + metadata, so users can save/open
    # the response anywhere and still decompress later.
    archive_b64 = base64.b64encode(archive_bytes).decode("ascii")
    return JsonResponse(
        {
            "run_id": run_id,
            "codec": meta["codec"],
            "ratio": ratio,
            "comp_ms": comp_ms,
            "lossless_proof": {"sha256": meta["sha256"], "orig_size": meta["orig_size"]},
            "features": {"entropy": meta["entropy"], "content_type": meta["content_type"]},
            "chunk_count": meta["chunk_count"],
            "gpu_accelerated": meta["gpu_accelerated"],
            "streaming": meta["streaming"],
            "filename": meta["filename"],
            "download_url": f"/api/v1/download/{run_id}",
            "archive_size_bytes": archive_size_bytes,
            "status_message": meta.get("status_message"),
            "archive_b64": archive_b64,
        }
    )


# ==========================================================
# VERIFY ONLY (NO DOWNLOAD)
# ==========================================================
@csrf_exempt
def api_decompress_verify(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    up = request.FILES.get("file")
    if not up:
        return JsonResponse({"error": "file is required"}, status=400)

    archive_bytes = up.read()
    try:
        original_bytes, meta, decomp_ms = decompress_advanced(archive_bytes)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)

    return JsonResponse(
        {
            "status": "ok",
            "filename": meta["filename"],
            "sha256": meta["sha256"],
            "orig_size": len(original_bytes),
            "codec": meta["codec"],
            "decomp_ms": decomp_ms,
        }
    )


# ==========================================================
# DECOMPRESS + DOWNLOAD (UPLOAD ARCHIVE)
# ==========================================================
@csrf_exempt
def api_decompress_download(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    up = request.FILES.get("file")
    if not up:
        return JsonResponse({"error": "file is required"}, status=400)

    archive_bytes = up.read()
    try:
        original_bytes, meta, _ = decompress_advanced(archive_bytes)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)

    import mimetypes
    import urllib.parse
    from django.http import HttpResponse

    filename = os.path.basename(meta.get("filename") or "output.bin")
    content_type = (
        meta.get("content_type")
        or meta.get("features", {}).get("content_type")
        or "application/octet-stream"
    )

    sniff_ct, sniff_ext = _sniff_content_type_and_ext(original_bytes)
    if content_type == "application/octet-stream" and sniff_ct:
        content_type = sniff_ct

    # If filename has no extension or is a generic .bin, try to restore a usable one.
    if filename.lower().endswith(".bin") and sniff_ext:
        filename = os.path.splitext(filename)[0] + sniff_ext

    if "." not in filename and content_type != "application/octet-stream":
        ext = mimetypes.guess_extension(content_type)
        if ext:
            filename += ext
    elif "." not in filename and sniff_ext:
        filename += sniff_ext

    response = HttpResponse(original_bytes, content_type=content_type)
    quoted_filename = urllib.parse.quote(filename)
    response["Content-Disposition"] = f'attachment; filename="{filename}"; filename*=UTF-8\'\'{quoted_filename}'
    response["X-AHAC-SHA256"] = str(meta.get("sha256") or "")
    response["Access-Control-Expose-Headers"] = "X-AHAC-SHA256, Content-Disposition"
    return response


# ==========================================================
# DECOMPRESS FROM STORED RUN
# ==========================================================
def api_decompress_download_run(request, run_id: int):
    run = get_run(int(run_id))
    if not run:
        return JsonResponse({"error": "run not found"}, status=404)

    path = run["archive_path"]
    if not os.path.exists(path):
        return JsonResponse({"error": "archive missing"}, status=404)

    with open(path, "rb") as f:
        archive_bytes = f.read()

    try:
        original_bytes, meta, _ = decompress_advanced(archive_bytes)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)

    # If the stored artifact was a raw fallback, recover original filename from DB.
    if meta.get("codec") == "raw" and run.get("filename"):
        meta["filename"] = run["filename"]

    import mimetypes
    import urllib.parse
    from django.http import HttpResponse

    filename = os.path.basename(meta.get("filename") or "output.bin")
    content_type = (
        meta.get("content_type")
        or meta.get("features", {}).get("content_type")
        or "application/octet-stream"
    )

    sniff_ct, sniff_ext = _sniff_content_type_and_ext(original_bytes)
    if content_type == "application/octet-stream" and sniff_ct:
        content_type = sniff_ct

    if filename.lower().endswith(".bin") and sniff_ext:
        filename = os.path.splitext(filename)[0] + sniff_ext

    if "." not in filename and content_type != "application/octet-stream":
        ext = mimetypes.guess_extension(content_type)
        if ext:
            filename += ext
    elif "." not in filename and sniff_ext:
        filename += sniff_ext

    response = HttpResponse(original_bytes, content_type=content_type)
    quoted_filename = urllib.parse.quote(filename)
    response["Content-Disposition"] = f'attachment; filename="{filename}"; filename*=UTF-8\'\'{quoted_filename}'
    response["Access-Control-Expose-Headers"] = "Content-Disposition"
    return response


# ==========================================================
# DOWNLOAD STORED ARCHIVE
# ==========================================================
def api_download(request, run_id: int):
    run = get_run(int(run_id))
    if not run:
        return JsonResponse({"error": "run not found"}, status=404)

    path = run["archive_path"]
    if not os.path.exists(path):
        return JsonResponse({"error": "archive missing"}, status=404)

    return FileResponse(
        open(path, "rb"),
        as_attachment=True,
        filename=os.path.basename(path),
        content_type="application/octet-stream",
    )


# ==========================================================
# RUN LIST
# ==========================================================
def api_runs(request):
    return JsonResponse({"runs": list_runs(100)})


def api_run_events(request, run_id: int):
    return JsonResponse({"events": list_run_events(int(run_id), limit=300)})
