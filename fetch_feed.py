"""Public feed of official Bilibili uploads from 崩坏：星穹铁道 (UID 1340190821).

The public web listing is sampled rather than queried aggressively. Failures do
not overwrite a previously verified snapshot. No user credentials or cookies.
"""
from __future__ import annotations
import argparse, datetime as dt, email.utils, html, json, os, pathlib, re, sys, tempfile, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

UID = int(os.environ.get("BILI_UID", "1340190821"))
TIMEOUT = int(os.environ.get("REQUEST_TIMEOUT", "25"))
UA = "LangBot-official-feed/1.0 (+public official video feed; no credentials)"
LINKS = "https://www.bilibili.com/video/"
TITLE_WINNER = re.compile(r"恭喜.{0,48}(中奖|获奖)|中奖公告|中奖名单", re.I)

def get_json(url, referer="https://www.bilibili.com/"):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json", "Referer": referer})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
            raw = response.read(2_000_000)
    except Exception as e:
        print("upstream request failed:", type(e).__name__, file=sys.stderr)
        raise RuntimeError("upstream unavailable") from e
    try:
        obj = json.loads(raw)
    except Exception as e:
        raise RuntimeError("upstream returned non-JSON") from e
    if not isinstance(obj, dict):
        raise RuntimeError("upstream response is not an object")
    return obj

def verify_account():
    # The public card endpoint sometimes returns a degraded payload without badge keys.
    # Require a positive badge, and retry only such incomplete responses, not bad identities.
    for attempt in range(3):
        d = get_json("https://api.bilibili.com/x/web-interface/card?mid=" + str(UID))
        if d.get("code") != 0:
            raise RuntimeError("account identity unavailable")
        card = d.get("data", {}).get("card", {})
        if str(card.get("mid")) != str(UID) or card.get("name") != "崩坏星穹铁道":
            raise RuntimeError("official account identity mismatch")
        official = card.get("Official") or {}
        verify = card.get("official_verify") or {}
        # Bilibili docs: verified badge type 1 = verified; role 3=company.
        if official.get("type") == 1 and official.get("role") in (3,4,5,6) and "官方账号" in (official.get("title") or verify.get("desc") or ""):
            return card
        if official.get("type") in (0, -1) or (verify and verify.get("type") in (0, -1)):
            raise RuntimeError("account is not verified official account")
        if attempt < 2:
            time.sleep(2)
    raise RuntimeError("official verification badge missing from incomplete public profile")

def fetch_entries():
    d = get_json("https://api.bilibili.com/x/series/recArchivesByKeywords?" + urllib.parse.urlencode({"mid": UID, "keywords": "", "ps": 20, "pn": 1}))
    if d.get("code") != 0 or not isinstance(d.get("data"), dict):
        raise RuntimeError("public official upload listing unavailable")
    raw = d["data"].get("archives")
    if not isinstance(raw, list):
        raise RuntimeError("upload listing missing archive array")
    items, excluded = {}, 0
    for x in raw[:20]:
        # Do not trust arbitrary listing data; accept only posts returned for this official UID.
        if not isinstance(x, dict) or x.get("upMid") != UID:
            continue
        bv, title = x.get("bvid"), x.get("title")
        if not isinstance(bv, str) or not re.fullmatch(r"BV[A-Za-z0-9]{10}", bv):
            continue
        if not isinstance(title, str) or not title.strip():
            continue
        if x.get("state", 0) != 0:
            continue
        title = html.unescape(title).strip()
        if TITLE_WINNER.search(title):
            excluded += 1
            continue
        timestamp = x.get("pubdate") or x.get("ctime")
        if not isinstance(timestamp, int) or not 0 < timestamp < 4102444800:
            continue
        items[bv] = {"id": "bili:" + bv, "bvid": bv, "title": title, "link": LINKS + bv, "pubDate": dt.datetime.fromtimestamp(timestamp, dt.timezone.utc).isoformat().replace("+00:00", "Z"), "_ts": timestamp, "description": str(x.get("desc") or "").strip()[:500], "thumbnail": (str(x.get("pic") or "").replace("http://", "https://", 1)), "author": "崩坏星穹铁道"}
    if not items:
        raise RuntimeError("no official upload entries returned")
    return sorted(items.values(), key=lambda i: (i["_ts"], i["bvid"]), reverse=True), excluded

def write_atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name("." + path.name + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)

def make_rss(items, card, updated):
    root = ET.Element("rss", version="2.0"); ch = ET.SubElement(root, "channel")
    for k,v in [("title", "崩坏：星穹铁道｜B站官方投稿"),("link", f"https://space.bilibili.com/{UID}/video"),("description","官方账号公开投稿快照；不含中奖播报，不含哔哩哔哩纯文字动态。"),("language","zh-CN"),("lastBuildDate",email.utils.format_datetime(updated,usegmt=True))]: ET.SubElement(ch,k).text=v
    for i in items:
        item = ET.SubElement(ch,"item")
        for k,v in [("title",i["title"]),("link",i["link"]),("guid",i["link"]),("pubDate",email.utils.format_datetime(dt.datetime.fromtimestamp(i["_ts"],dt.timezone.utc))),("author",i["author"]),("description",i["description"] or i["title"])]: ET.SubElement(item,k).text=v
    ET.indent(root,space="  ")
    return ET.tostring(root,encoding="utf-8",xml_declaration=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("--output",default="docs");args=p.parse_args();out=pathlib.Path(args.output)
    card=verify_account()
    items, excluded=fetch_entries(); now=dt.datetime.now(dt.timezone.utc)
    for item in items:item.pop("_ts")
    data={"status":"ok","source":"bilibili-public-upload-listing","official":True,"uid":UID,"author":card["name"],"scope":"official_uploads_only","winner_broadcasts_excluded":excluded,"checked_at":now.isoformat().replace("+00:00","Z"),"items":items}
    write_atomic(out/"feed.json",json.dumps(data,ensure_ascii=False,indent=2).encode("utf-8"))
    write_atomic(out/"feed.xml",make_rss([{**x,"_ts":int(dt.datetime.fromisoformat(x["pubDate"].replace("Z","+00:00")).timestamp())} for x in items],card,now))
    print(json.dumps({"status":"ok","items":len(items),"winner_broadcasts_excluded":excluded,"latest":items[0]["id"]},ensure_ascii=False))

if __name__ == "__main__":
    try:main()
    except Exception as e:
        print(json.dumps({"status":"error","message":str(e)},ensure_ascii=False),file=sys.stderr);sys.exit(1)
