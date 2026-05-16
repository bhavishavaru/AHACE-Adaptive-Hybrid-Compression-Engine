import json
from django.db import connection

def sp_get_or_create_file(sha256: str, filename: str, size_bytes: int, mime: str | None) -> int:
    with connection.cursor() as cursor:
        cursor.execute("CALL sp_get_or_create_file(%s,%s,%s,%s)", [sha256, filename, size_bytes, mime])
        row = cursor.fetchone()
        if row is None or row[0] is None:
            raise RuntimeError("sp_get_or_create_file returned no result")
        return int(row[0])

def sp_create_run(
    file_id: int, objective: str, codec: str, params: dict,
    orig_size_bytes: int, archive_size_bytes: int, ratio: float,
    comp_ms: int, archive_path: str, status: str

    
) -> int:
    with connection.cursor() as cursor:
        cursor.execute(
            "CALL sp_create_run(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            [
                file_id, objective, codec, json.dumps(params),
                orig_size_bytes, archive_size_bytes, ratio,
                comp_ms, archive_path, status
            ],
        )
        row = cursor.fetchone()
        if row is None or row[0] is None:
            raise RuntimeError("sp_create_run returned no result")
        return int(row[0])

def sp_add_run_event(run_id: int, step: str, message: str):
    with connection.cursor() as cursor:
        cursor.execute("CALL sp_add_run_event(%s,%s,%s)", [run_id, step, message])

def list_runs(limit: int = 100):
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT r.id, f.filename, f.size_bytes, r.codec, r.ratio, r.comp_ms, r.status, r.created_at
            FROM compression_runs r
            JOIN files f ON f.id = r.file_id
            ORDER BY r.id DESC
            LIMIT %s
            """,
            [limit],
        )
        if cursor.description is None:
            return []
        cols = [c[0] for c in cursor.description]
        return [dict(zip(cols, row)) for row in cursor.fetchall()]

def get_run(run_id: int):
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT r.id, r.archive_path, r.codec, r.params_json, r.ratio, r.comp_ms, r.decomp_ms, r.status,
                   f.filename, f.sha256, f.size_bytes
            FROM compression_runs r
            JOIN files f ON f.id = r.file_id
            WHERE r.id=%s
            """,
            [run_id],
        )
        row = cursor.fetchone()
        if not row:
            return None
        if cursor.description is None:
            raise RuntimeError("get_run has no cursor description")
        cols = [c[0] for c in cursor.description]
        return dict(zip(cols, row))


def list_run_events(run_id: int, limit: int = 200):
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT id, run_id, step, message, at_ts
            FROM run_events
            WHERE run_id=%s
            ORDER BY id ASC
            LIMIT %s
            """,
            [run_id, limit],
        )
        if cursor.description is None:
            return []
        cols = [c[0] for c in cursor.description]
        return [dict(zip(cols, row)) for row in cursor.fetchall()]
