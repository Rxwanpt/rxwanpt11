import base64
import gzip
import http.client
import json
import queue
import ssl
import threading
import urllib.parse
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple


class TursoRow:
    """sqlite3.Row-compatible row supporting dict(row), row['col'], and row[idx]."""

    def __init__(self, cols: Sequence[str], values: Sequence[Any]):
        self._cols = list(cols)
        self._values = list(values)
        self._map = {c: v for c, v in zip(self._cols, self._values)}

    def keys(self) -> List[str]:
        return list(self._cols)

    def __getitem__(self, key: Any) -> Any:
        if isinstance(key, (int, slice)):
            return self._values[key]
        if key in self._map:
            return self._map[key]
        raise KeyError(key)

    def __contains__(self, key: object) -> bool:
        return key in self._map

    def __iter__(self):
        return iter(self._values)

    def __len__(self) -> int:
        return len(self._values)

    def __repr__(self) -> str:
        return f"TursoRow({self._map!r})"


class TursoCursor:
    def __init__(
        self,
        cols: Sequence[str],
        rows: List[TursoRow],
        lastrowid: Optional[int] = None,
        rowcount: int = -1,
    ):
        self._cols = list(cols)
        self._rows = rows
        self._idx = 0
        self.lastrowid = lastrowid
        self.rowcount = rowcount
        self.description = [(c, None, None, None, None, None, None) for c in self._cols] if self._cols else None

    def fetchone(self) -> Optional[TursoRow]:
        if self._idx >= len(self._rows):
            return None
        row = self._rows[self._idx]
        self._idx += 1
        return row

    def fetchall(self) -> List[TursoRow]:
        rem = self._rows[self._idx :]
        self._idx = len(self._rows)
        return rem


def _normalize_turso_url(raw_url: str) -> str:
    url = (raw_url or "").strip().rstrip("/")
    if url.startswith("libsql://"):
        url = "https://" + url[len("libsql://") :]
    elif url.startswith("wss://"):
        url = "https://" + url[len("wss://") :]
    elif url.startswith("ws://"):
        url = "http://" + url[len("ws://") :]
    if not url.endswith("/v2/pipeline"):
        url = f"{url}/v2/pipeline"
    return url


def _encode_arg(val: Any) -> Dict[str, Any]:
    if val is None:
        return {"type": "null"}
    if isinstance(val, bool):
        return {"type": "integer", "value": "1" if val else "0"}
    if isinstance(val, int):
        return {"type": "integer", "value": str(val)}
    if isinstance(val, float):
        return {"type": "float", "value": val}
    if isinstance(val, (bytes, bytearray)):
        return {"type": "blob", "base64": base64.b64encode(bytes(val)).decode("ascii")}
    return {"type": "text", "value": str(val)}


def _decode_cell(cell: Dict[str, Any]) -> Any:
    ctype = cell.get("type")
    if ctype == "null":
        return None
    if ctype == "integer":
        return int(cell["value"])
    if ctype == "float":
        return float(cell["value"])
    if ctype == "blob":
        return base64.b64decode(cell.get("base64", ""))
    if ctype == "text":
        return str(cell.get("value", ""))
    return cell.get("value")


def _split_sql_statements(script: str) -> List[str]:
    stmts: List[str] = []
    buf: List[str] = []
    in_single = False
    in_double = False
    in_line_comment = False
    i = 0
    n = len(script)
    while i < n:
        ch = script[i]
        nxt = script[i + 1] if i + 1 < n else ""
        if in_line_comment:
            buf.append(ch)
            if ch == "\n":
                in_line_comment = False
        elif in_single:
            buf.append(ch)
            if ch == "'" and nxt == "'":
                buf.append(nxt)
                i += 1
            elif ch == "'":
                in_single = False
        elif in_double:
            buf.append(ch)
            if ch == '"':
                in_double = False
        else:
            if ch == "-" and nxt == "-":
                in_line_comment = True
                buf.append(ch)
                buf.append(nxt)
                i += 1
            elif ch == "'":
                in_single = True
                buf.append(ch)
            elif ch == '"':
                in_double = True
                buf.append(ch)
            elif ch == ";":
                stmt = "".join(buf).strip()
                if stmt:
                    stmts.append(stmt)
                buf = []
            else:
                buf.append(ch)
        i += 1
    tail = "".join(buf).strip()
    if tail:
        stmts.append(tail)
    return stmts


_POOL_LOCK = threading.Lock()
_HOST_POOLS: Dict[Tuple[str, str, int], queue.LifoQueue] = {}
_SSL_CONTEXT = ssl.create_default_context()


def _get_host_pool(scheme: str, host: str, port: int) -> queue.LifoQueue:
    key = (scheme, host, port)
    with _POOL_LOCK:
        pool = _HOST_POOLS.get(key)
        if pool is None:
            pool = queue.LifoQueue(maxsize=12)
            _HOST_POOLS[key] = pool
        return pool


def _open_http_conn(scheme: str, host: str, port: int, timeout: float) -> http.client.HTTPConnection:
    if scheme == "https":
        return http.client.HTTPSConnection(host, port=port, timeout=timeout, context=_SSL_CONTEXT)
    return http.client.HTTPConnection(host, port=port, timeout=timeout)


class TursoConnection:
    """Keep-Alive pooled DB-API-like connection backed by Turso Hrana HTTP /v2/pipeline."""

    def __init__(self, database_url: str, auth_token: str, timeout: float = 15.0):
        self.pipeline_url = _normalize_turso_url(database_url)
        parsed = urllib.parse.urlparse(self.pipeline_url)
        self._scheme = parsed.scheme or "https"
        self._host = parsed.hostname or ""
        self._port = parsed.port or (443 if self._scheme == "https" else 80)
        self._path = parsed.path or "/v2/pipeline"
        self.auth_token = (auth_token or "").strip()
        self.timeout = timeout
        self.row_factory = None

    def _send_http(self, body: bytes, headers: Dict[str, str]) -> bytes:
        pool = _get_host_pool(self._scheme, self._host, self._port)
        conn: Optional[http.client.HTTPConnection] = None
        for attempt in range(2):
            try:
                if attempt == 0:
                    try:
                        conn = pool.get_nowait()
                    except queue.Empty:
                        conn = _open_http_conn(self._scheme, self._host, self._port, self.timeout)
                else:
                    conn = _open_http_conn(self._scheme, self._host, self._port, self.timeout)

                conn.timeout = self.timeout
                conn.request("POST", self._path, body=body, headers=headers)
                resp = conn.getresponse()
                raw = resp.read()
                if "gzip" in (resp.getheader("Content-Encoding") or "").lower() and raw:
                    raw = gzip.decompress(raw)
                if resp.status >= 400:
                    err_text = raw.decode("utf-8", errors="ignore")
                    try:
                        conn.close()
                    except Exception:
                        pass
                    raise RuntimeError(f"Turso HTTP {resp.status}: {err_text}")
                try:
                    pool.put_nowait(conn)
                except queue.Full:
                    conn.close()
                return raw
            except (http.client.HTTPException, OSError):
                if conn is not None:
                    try:
                        conn.close()
                    except Exception:
                        pass
                    conn = None
                if attempt == 1:
                    raise
        raise RuntimeError("Turso HTTP request failed")

    def _post_pipeline(self, stmts: List[Tuple[str, Sequence[Any]]]) -> List[Dict[str, Any]]:
        reqs: List[Dict[str, Any]] = []
        for sql, params in stmts:
            stmt_obj: Dict[str, Any] = {"sql": sql}
            if params:
                stmt_obj["args"] = [_encode_arg(p) for p in params]
            reqs.append({"type": "execute", "stmt": stmt_obj})
        reqs.append({"type": "close"})

        body = json.dumps({"requests": reqs}, separators=(",", ":")).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Accept-Encoding": "gzip",
            "Connection": "keep-alive",
        }
        if self.auth_token:
            headers["Authorization"] = f"Bearer {self.auth_token}"

        raw = self._send_http(body, headers)
        parsed = json.loads(raw.decode("utf-8"))

        results = parsed.get("results") or []
        out: List[Dict[str, Any]] = []
        for idx in range(len(stmts)):
            item = results[idx] if idx < len(results) else {}
            if item.get("type") == "error":
                msg = (item.get("error") or {}).get("message") or str(item)
                raise RuntimeError(f"Turso SQL error: {msg}")
            res_obj = ((item.get("response") or {}).get("result")) or {}
            out.append(res_obj)
        return out

    @staticmethod
    def _res_to_cursor(res: Dict[str, Any]) -> TursoCursor:
        cols = [c.get("name", f"col_{i}") for i, c in enumerate(res.get("cols") or [])]
        rows = [
            TursoRow(cols, [_decode_cell(cell) for cell in raw_row])
            for raw_row in (res.get("rows") or [])
        ]
        raw_rowid = res.get("last_insert_rowid")
        lastrowid = int(raw_rowid) if raw_rowid not in (None, "") else None
        rowcount = int(res.get("affected_row_count") or 0)
        return TursoCursor(cols, rows, lastrowid=lastrowid, rowcount=rowcount)

    def execute_batch(self, statements: Sequence[Tuple[str, Iterable[Any]]]) -> List[TursoCursor]:
        if not statements:
            return []
        all_reads = all(
            sql.lstrip().upper().startswith(("SELECT", "PRAGMA", "WITH"))
            for sql, _ in statements
        )
        if all_reads:
            batch = [(sql, tuple(params)) for sql, params in statements]
            results = self._post_pipeline(batch)
            return [self._res_to_cursor(r) for r in results]
        batch: List[Tuple[str, Sequence[Any]]] = [("PRAGMA foreign_keys = ON", ())]
        for sql, params in statements:
            batch.append((sql, tuple(params)))
        results = self._post_pipeline(batch)
        return [self._res_to_cursor(r) for r in results[1:]]

    def execute(self, sql: str, params: Iterable[Any] = ()) -> TursoCursor:
        sql_clean = sql.strip()
        upper = sql_clean.upper()
        if upper.startswith("PRAGMA FOREIGN_KEYS"):
            return TursoCursor([], [], lastrowid=None, rowcount=0)

        is_read = upper.startswith("SELECT") or upper.startswith("PRAGMA") or upper.startswith("WITH")
        if is_read:
            results = self._post_pipeline([(sql, tuple(params))])
            return self._res_to_cursor(results[0])

        results = self._post_pipeline(
            [
                ("PRAGMA foreign_keys = ON", ()),
                (sql, tuple(params)),
            ]
        )
        return self._res_to_cursor(results[1])

    def executescript(self, sql_script: str) -> None:
        stmts = _split_sql_statements(sql_script)
        if not stmts:
            return
        batch = [("PRAGMA foreign_keys = ON", ())] + [(s, ()) for s in stmts]
        self._post_pipeline(batch)

    def commit(self) -> None:
        return None

    def close(self) -> None:
        return None
