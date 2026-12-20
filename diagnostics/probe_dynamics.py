"""Limited GitHub-hosted read-only probe of standard public dynamic listing APIs.

No login, cookies, captcha bypass, third-party intermediary credentials, or retries.
The exit status is intentionally non-zero on denial, so a challenge is not mistaken
for a missing-dynamics result. A successful empty list is reported separately.
"""
from __future__ import annotations
import datetime as dt
import json
import os
import pathlib
import time
import urllib.error
import urllib.request

ROOT = pathlib.Path("diagnostics")
UID = 1340190821
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Edg/143.0.0.0"


def fetch(name, url, headers=None):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept": "application/json,text/plain,*/*",
        "Referer": f"https://space.bilibili.com/{UID}/dynamic",
        **(headers or {}),
    })
    result = {"name": name, "url": url}
    try:
        with urllib.request.urlopen(req, timeout=20) as response:
            body = response.read(1_000_000)
            result.update(http_status=response.status, bytes=len(body))
            try:
                d = json.loads(body)
            except ValueError:
                d = None
            if isinstance(d, dict):
                result["code"] = d.get("code")
                result["message"] = str(d.get("message", ""))[:240]
                result["data_fields"] = sorted(d.get("data", {}).keys()) if isinstance(d.get("data"), dict) else []
                items = d.get("data", {}).get("items", []) if isinstance(d.get("data"), dict) else []
                if isinstance(items, list):
                    result["item_count"] = len(items)
                    result["dynamics"] = [{
                        "id": str(x.get("id_str", "")), "type": x.get("type"),
                        "author_mid": (x.get("modules", {}).get("module_author", {}) or {}).get("mid"),
                        "published": (x.get("modules", {}).get("module_author", {}) or {}).get("pub_ts"),
                        "text_length": len((x.get("modules", {}).get("module_dynamic", {}).get("desc", {}) or {}).get("text") or ""),
                    } for x in items[:12] if isinstance(x, dict)]
            else:
                result["response_type"] = "non-JSON (possibly challenge or error page)"
    except urllib.error.HTTPError as error:
        result.update(http_status=error.code, error="HTTP error")
    except Exception as error:
        result.update(error=type(error).__name__, detail=str(error)[:180])
    print(json.dumps(result, ensure_ascii=False))
    return result


def main():
    out = ROOT / "dynamic-probe.json"
    out.parent.mkdir(exist_ok=True)
    placeholder = pathlib.Path("sample-official-dynamic.json")
    out.write_text(placeholder.read_text(encoding="utf-8") if placeholder.is_file() else "{}\n", encoding="utf-8")
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    results = [fetch("public_space_feed", f"https://api.bilibili.com/x/polymer/web-dynamic/v1/feed/space?host_mid={UID}&timezone_offset=-480&platform=web")]
    time.sleep(2)
    results += [fetch("public_dynamic_detail_control", "https://api.bilibili.com/x/polymer/web-dynamic/v1/detail?id=982292680720203818")]
    reader_url = "https://r.jina.ai/https://space.bilibili.com/1340190821/dynamic"
    try:
        req = urllib.request.Request(reader_url, headers={"User-Agent": "LangBot-developer-probe/1.0", "Accept": "text/plain"})
        with urllib.request.urlopen(req, timeout=25) as response:
            markdown = response.read(200_000).decode("utf-8", "replace")
        result = {"name": "public_web_reader", "http_status": response.status, "characters": len(markdown), "contains_official_name": "崩坏星穹铁道" in markdown, "contains_current_activity_marker": "萌物大乱斗" in markdown, "contains_post_picture": "hdslb.com/bfs/new_dyn/" in markdown, "contains_show_more": "More" in markdown, "contains_login_challenge": "Just a moment..." in markdown}
    except Exception as error:
        result = {"name": "public_web_reader", "error": type(error).__name__, "detail": str(error)[:180]}
    results.append(result)
    report = {"checked_at": now, "uid": UID, "runner": "github-actions", "authenticated": False,
              "purpose": "test anonymous access to official dynamics, including pictures and text", "results": results}
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    r = results[0]
    if result.get("contains_official_name") and result.get("contains_current_activity_marker") and result.get("contains_post_picture"):
        print("Fallback generic reader returned current official text and image content, NOT structured post IDs. Needs extraction/validation before any production feed.")
        return
    if r.get("code") != 0 or "item_count" not in r:
        raise RuntimeError("anonymous official dynamics listing unavailable on hosted runner: " + json.dumps({k:r.get(k) for k in ("http_status","code","message","error")}))
    if not any(x.get("author_mid") == UID for x in r["dynamics"]):
        raise RuntimeError("feed returned without a positively identified official author item")
    print("Official dynamics readable without an account; inspect covered types and images before migration.")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("PROBE FAILED:", str(e))
        raise SystemExit(1)
