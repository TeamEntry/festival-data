"""_site/ 에 앱이 받는 파일(api/v1)과 사람이 보는 페이지를 만듭니다."""
import datetime
import html
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from festival_data import FESTIVALS, ROOT, festival_ids, image_files, load, minutes, revision  # noqa: E402

SITE = os.path.join(ROOT, "_site")
REPOSITORY = "https://github.com/TeamEntry/festival-data"
SCHEMA_VERSION = 1


def image_path(festival_id, name, rev):
    stem, ext = os.path.splitext(name)
    return f"images/{festival_id}/{stem}.{rev}{ext}"


def api_festival(festival_id, rev):
    f = load(festival_id)
    paths = {name: image_path(festival_id, name, rev) for name in image_files(f)}
    poster = f.get("poster")
    site_map = f.get("siteMap")
    return {
        "id": f["id"],
        "revision": rev,
        "name": f["name"],
        "year": f["year"],
        "firstDay": f["firstDay"],
        "dayCount": f["dayCount"],
        "timeZone": "Asia/Seoul",
        "venue": f["venue"],
        "venueLocation": f.get("venueLocation"),
        "colorHex": f["colorHex"],
        "status": f["status"],
        "timetablePublished": f["timetablePublished"],
        "tickets": f.get("tickets", []),
        "poster": None if poster is None else {
            "image": paths[poster["file"]],
            "lineupImage": paths.get(poster.get("lineupFile")) if poster.get("lineupFile") else None,
            "backgroundHex": poster.get("backgroundHex"),
        },
        "siteMap": None if site_map is None else {
            "image": paths[site_map["file"]],
            "year": site_map["year"],
        },
        "stages": [
            {
                "id": s["id"],
                "name": s["name"],
                "walkingMinutes": s.get("walkingMinutes", {}),
                "location": s.get("location"),
            }
            for s in f.get("stages", [])
        ],
        "artists": [
            {
                "id": a["id"],
                "name": a["name"],
                "aliases": a.get("aliases", []),
                "genres": a.get("genres", []),
            }
            for a in f.get("artists", [])
        ],
        "performances": [
            {
                "id": p["id"],
                "artist": p["artist"],
                "stage": p["stage"],
                "day": p["day"],
                "start": p["start"],
                "end": p["end"],
                "state": p.get("state", "scheduled"),
            }
            for p in f.get("performances", [])
        ],
    }, paths


def write_json(path, value):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as out:
        json.dump(value, out, ensure_ascii=False, separators=(",", ":"))


STYLE = """
body{margin:0;font-family:-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo",sans-serif;background:#f6f6f8;color:#15161c}
header{padding:24px 20px 8px}h1{font-size:24px;margin:0 0 4px}h2{font-size:18px;margin:28px 0 10px}
.sub{color:#5d6070;font-size:14px}main{padding:0 20px 40px;max-width:1100px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:16px}
.card{text-decoration:none;color:inherit}.card img,.card .ph{width:100%;aspect-ratio:3/4;object-fit:cover;border-radius:10px;background:#dfe1e8;display:block}
.card b{display:block;margin-top:8px;font-size:15px}.card span{font-size:13px;color:#5d6070}
.tag{display:inline-block;font-size:12px;padding:2px 8px;border-radius:99px;background:#e6e8ef;margin-right:4px}
.top{display:flex;gap:20px;flex-wrap:wrap}.top img{max-width:280px;border-radius:10px}
table{border-collapse:collapse;font-size:13px;background:#fff}td,th{border:1px solid #e3e4ea;padding:4px 6px;vertical-align:top;text-align:left}
th{background:#f0f1f5}.cancelled{text-decoration:line-through;color:#999}.changed{color:#b04a00}
.lineup{columns:3 180px;font-size:14px}a{color:#3346c8}
"""


def page(title, body):
    return f"""<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><style>{STYLE}</style><body>{body}</body></html>"""


def period_text(f):
    first = datetime.date.fromisoformat(f["firstDay"])
    last = first + datetime.timedelta(days=f["dayCount"] - 1)
    return f"{first.isoformat()} ~ {last.isoformat()}" if f["dayCount"] > 1 else first.isoformat()


def festival_page(festival_id, api, paths):
    f = load(festival_id)
    e = html.escape
    parts = [f"<header><a href='../index.html'>전체 목록</a><h1>{e(f['name'])}</h1>",
             f"<div class='sub'>{period_text(f)} · {e(f['venue'])} · 수정 {revision(festival_id)}</div></header><main>"]
    parts.append("<div class='top'>")
    if api["poster"]:
        parts.append(f"<img src='../{api['poster']['image']}' alt='포스터'>")
    if api["siteMap"]:
        note = "" if api["siteMap"]["year"] >= f["year"] else f" ({api['siteMap']['year']}년 지도)"
        parts.append(f"<div><img src='../{api['siteMap']['image']}' alt='현장 지도'><div class='sub'>현장 지도{note}</div></div>")
    parts.append("</div><h2>정보</h2><ul>")
    parts.append(f"<li>상태: {'취소' if f['status'] == 'cancelled' else '예정대로'}</li>")
    parts.append(f"<li>타임테이블: {'공개' if f['timetablePublished'] else '아직 안 나옴'}</li>")
    for t in f.get("tickets", []):
        parts.append(f"<li>예매: <a href='{e(t['url'])}'>{e(t['seller'])}</a></li>")
    for s in f.get("sources", []):
        parts.append(f"<li>출처: <a href='{e(s['url'])}'>{e(s['label'])}</a></li>")
    parts.append(f"<li><a href='{REPOSITORY}/commits/main/festivals/{festival_id}'>바뀐 기록</a></li></ul>")
    if f.get("notes"):
        parts.append(f"<h2>메모</h2><p class='sub' style='white-space:pre-line'>{e(f['notes'])}</p>")
    artists = {a["id"]: a for a in f.get("artists", [])}
    stages = f.get("stages", [])
    performances = f.get("performances", [])
    if performances:
        days = sorted({p["day"] for p in performances})
        first = datetime.date.fromisoformat(f["firstDay"])
        groups = {}
        for p in performances:
            day = datetime.date.fromisoformat(p["day"])
            key = day if minutes(p["start"]) >= 6 * 60 or day == first else day - datetime.timedelta(days=1)
            groups.setdefault(key, []).append(p)
        for day in sorted(groups):
            parts.append(f"<h2>{day.isoformat()} 타임테이블</h2><table><tr>")
            parts.append("".join(f"<th>{e(s['name'])}</th>" for s in stages) + "</tr><tr>")
            for s in stages:
                rows = sorted((p for p in groups[day] if p["stage"] == s["id"]), key=lambda p: (p["day"], p["start"]))
                cells = []
                for p in rows:
                    state = p.get("state", "scheduled")
                    name = e(artists.get(p["artist"], {}).get("name", p["artist"]))
                    cells.append(f"<div class='{state}'>{p['start']}~{p['end']} {name}</div>")
                parts.append(f"<td>{''.join(cells)}</td>")
            parts.append("</tr></table>")
    if artists:
        parts.append(f"<h2>라인업 {len(artists)}팀</h2><div class='lineup'>")
        parts.append("".join(f"<div>{e(a['name'])}</div>" for a in f.get("artists", [])))
        parts.append("</div>")
    parts.append("</main>")
    return page(f["name"], "".join(parts))


def index_page(entries, generated):
    e = html.escape
    today = datetime.date.today()
    upcoming, past = [], []
    for festival_id, api in entries:
        last = datetime.date.fromisoformat(api["firstDay"]) + datetime.timedelta(days=api["dayCount"] - 1)
        (past if last < today else upcoming).append((festival_id, api))
    def cards(items):
        out = ["<div class='grid'>"]
        for festival_id, api in items:
            image = f"<img src='{api['poster']['image']}' alt=''>" if api["poster"] else "<div class='ph'></div>"
            tags = []
            if not api["timetablePublished"]:
                tags.append("타임테이블 전")
            if api["status"] == "cancelled":
                tags.append("취소")
            out.append(f"<a class='card' href='festivals/{festival_id}.html'>{image}<b>{e(api['name'])}</b>"
                       f"<span>{period_text(api)} · {e(api['venue'])}</span><div>{''.join(f'<span class=tag>{t}</span>' for t in tags)}</div></a>")
        out.append("</div>")
        return "".join(out)
    upcoming.sort(key=lambda x: x[1]["firstDay"])
    past.sort(key=lambda x: x[1]["firstDay"], reverse=True)
    body = (f"<header><h1>Festband 데이터</h1><div class='sub'>앱에 나가는 페스티벌 {len(entries)}개 · 만든 때 {generated}"
            f" · <a href='{REPOSITORY}'>저장소</a> · <a href='{REPOSITORY}/commits/main'>바뀐 기록</a></div></header><main>"
            f"<h2>다가오는 페스티벌</h2>{cards(upcoming)}<h2>지난 페스티벌</h2>{cards(past)}</main>")
    return page("Festband 데이터", body)


def main():
    shutil.rmtree(SITE, ignore_errors=True)
    os.makedirs(SITE)
    generated = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime("%Y-%m-%d %H:%M")
    entries = []
    index = []
    for festival_id in festival_ids():
        rev = revision(festival_id)
        api, paths = api_festival(festival_id, rev)
        write_json(os.path.join(SITE, "api", "v1", "festivals", f"{festival_id}.json"), api)
        for name, target in paths.items():
            os.makedirs(os.path.dirname(os.path.join(SITE, target)), exist_ok=True)
            shutil.copy(os.path.join(FESTIVALS, festival_id, name), os.path.join(SITE, target))
        index.append({"id": festival_id, "revision": rev, "path": f"festivals/{festival_id}.json"})
        entries.append((festival_id, api))
        os.makedirs(os.path.join(SITE, "festivals"), exist_ok=True)
        with open(os.path.join(SITE, "festivals", f"{festival_id}.html"), "w", encoding="utf-8") as out:
            out.write(festival_page(festival_id, api, paths))
    published = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    write_json(
        os.path.join(SITE, "api", "v1", "index.json"),
        {"schemaVersion": SCHEMA_VERSION, "generatedAt": published, "festivals": index},
    )
    with open(os.path.join(SITE, "index.html"), "w", encoding="utf-8") as out:
        out.write(index_page(entries, generated))
    with open(os.path.join(SITE, ".nojekyll"), "w") as out:
        out.write("")
    print(f"만들었습니다: 페스티벌 {len(index)}개")


if __name__ == "__main__":
    main()
