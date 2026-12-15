"""festivals/<id>/festival.json 을 읽고 검사하는 공통 코드."""
import datetime
import hashlib
import json
import math
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FESTIVALS = os.path.join(ROOT, "festivals")
SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
TIME = re.compile(r"^([01][0-9]|2[0-3]):[0-5][0-9]$")
STATUS = {"scheduled", "cancelled"}
STATES = {"scheduled", "changed", "cancelled"}
MAX_IMAGE_BYTES = 3 * 1024 * 1024
MAX_OVERLAP_MINUTES = 15


def festival_ids():
    return sorted(
        name for name in os.listdir(FESTIVALS)
        if os.path.isfile(os.path.join(FESTIVALS, name, "festival.json"))
    )


def load(festival_id):
    with open(os.path.join(FESTIVALS, festival_id, "festival.json"), encoding="utf-8") as f:
        return json.load(f)


def image_files(festival):
    files = []
    poster = festival.get("poster") or {}
    for key in ("file", "lineupFile"):
        if poster.get(key):
            files.append(poster[key])
    site_map = festival.get("siteMap") or {}
    if site_map.get("file"):
        files.append(site_map["file"])
    return sorted(set(files))


def revision(festival_id):
    digest = hashlib.sha256()
    folder = os.path.join(FESTIVALS, festival_id)
    with open(os.path.join(folder, "festival.json"), "rb") as f:
        digest.update(f.read())
    for name in image_files(load(festival_id)):
        with open(os.path.join(folder, name), "rb") as f:
            digest.update(f.read())
    return digest.hexdigest()[:16]


def luminance(hex_color):
    value = int(hex_color[1:], 16)
    total = 0.0
    for weight, shift in ((0.2126, 16), (0.7152, 8), (0.0722, 0)):
        channel = (value >> shift & 0xFF) / 255
        channel = channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4
        total += weight * channel
    return total


def secondary_text_contrast(background_hex):
    background = [int(background_hex[i:i + 2], 16) for i in (1, 3, 5)]
    best = 0.0
    for text in ((34, 33, 31), (247, 247, 245)):
        mixed = [t * 0.8 + b * 0.2 for t, b in zip(text, background)]
        first = luminance("#%02X%02X%02X" % tuple(round(c) for c in mixed))
        second = luminance(background_hex)
        low, high = sorted((first, second))
        best = max(best, (high + 0.05) / (low + 0.05))
    return best


def minutes(text):
    hour, minute = text.split(":")
    return int(hour) * 60 + int(minute)


def check(festival_id):
    errors, warnings = [], []
    folder = os.path.join(FESTIVALS, festival_id)
    try:
        f = load(festival_id)
    except (OSError, json.JSONDecodeError) as error:
        return [f"festival.json 을 읽지 못했습니다: {error}"], []

    def need(key, kind):
        if not isinstance(f.get(key), kind):
            errors.append(f"{key} 가 없거나 형식이 틀렸습니다")
            return False
        return True

    if f.get("id") != festival_id:
        errors.append(f"id({f.get('id')})가 폴더 이름({festival_id})과 다릅니다")
    if not SLUG.match(festival_id):
        errors.append("id 는 영문 소문자, 숫자, 하이픈만 씁니다")
    for key, kind in (("name", str), ("year", int), ("firstDay", str), ("dayCount", int), ("venue", str), ("colorHex", str), ("timetablePublished", bool)):
        need(key, kind)
    if f.get("status") not in STATUS:
        errors.append("status 는 scheduled 또는 cancelled 입니다")
    first_day = None
    try:
        first_day = datetime.date.fromisoformat(f.get("firstDay", ""))
    except ValueError:
        errors.append("firstDay 는 YYYY-MM-DD 입니다")
    if isinstance(f.get("dayCount"), int) and not 1 <= f["dayCount"] <= 10:
        errors.append("dayCount 는 1~10 입니다")
    if isinstance(f.get("colorHex"), str) and not HEX.match(f["colorHex"]):
        errors.append("colorHex 는 #RRGGBB 입니다")
    location = f.get("venueLocation")
    if location is not None:
        if not all(isinstance(location.get(k), (int, float)) for k in ("latitude", "longitude", "radiusMeters")):
            errors.append("venueLocation 에 latitude, longitude, radiusMeters 가 다 있어야 합니다")
        elif not (33 <= location["latitude"] <= 39 and 124 <= location["longitude"] <= 132):
            warnings.append("venueLocation 이 한국 밖입니다")
    for ticket in f.get("tickets", []):
        if not str(ticket.get("url", "")).startswith("https://") or not ticket.get("seller"):
            errors.append(f"판매처 링크가 틀렸습니다: {ticket}")
    if not f.get("sources"):
        warnings.append("sources(출처)가 비어 있습니다")
    for source in f.get("sources", []):
        if not source.get("label") or not str(source.get("url", "")).startswith("http"):
            errors.append(f"출처 형식이 틀렸습니다: {source}")

    poster = f.get("poster")
    if poster is not None:
        if poster.get("backgroundHex") and not HEX.match(poster["backgroundHex"]):
            errors.append("poster.backgroundHex 는 #RRGGBB 입니다")
        elif poster.get("backgroundHex") and secondary_text_contrast(poster["backgroundHex"]) < 4.5:
            errors.append("poster.backgroundHex 위에서 보조 글자 대비가 4.5 보다 낮습니다")
        if not poster.get("file"):
            errors.append("poster.file 이 없습니다")
    site_map = f.get("siteMap")
    if site_map is not None:
        if not isinstance(site_map.get("year"), int):
            errors.append("siteMap.year 가 없습니다")
        elif isinstance(f.get("year"), int) and site_map["year"] > f["year"]:
            errors.append("siteMap.year 가 페스티벌 연도보다 늦습니다")
    for name in image_files(f):
        path = os.path.join(folder, name)
        if not os.path.isfile(path):
            errors.append(f"그림 파일이 없습니다: {name}")
        elif os.path.getsize(path) > MAX_IMAGE_BYTES:
            errors.append(f"그림이 3MB 를 넘습니다: {name}")

    stages = {s.get("id") for s in f.get("stages", [])}
    artists = {a.get("id") for a in f.get("artists", [])}
    for s in f.get("stages", []):
        if not SLUG.match(str(s.get("id"))) or not s.get("name"):
            errors.append(f"무대 형식이 틀렸습니다: {s}")
        stage_location = s.get("location")
        if stage_location and location and all(isinstance(location.get(k), (int, float)) for k in ("latitude", "longitude", "radiusMeters")):
            dy = (stage_location["latitude"] - location["latitude"]) * 111_320
            dx = (stage_location["longitude"] - location["longitude"]) * 111_320 * math.cos(math.radians(location["latitude"]))
            if math.hypot(dx, dy) > location["radiusMeters"]:
                errors.append(f"무대 {s.get('id')} 좌표가 행사장 반경 밖입니다")
    if len(stages) != len(f.get("stages", [])):
        errors.append("무대 id 가 겹칩니다")
    if len(artists) != len(f.get("artists", [])):
        errors.append("아티스트 id 가 겹칩니다")
    for a in f.get("artists", []):
        if not a.get("id") or not a.get("name"):
            errors.append(f"아티스트 형식이 틀렸습니다: {a}")

    performances = f.get("performances", [])
    if f.get("timetablePublished") and not performances:
        errors.append("timetablePublished 인데 공연이 없습니다")
    ids = [p.get("id") for p in performances]
    if len(set(ids)) != len(ids):
        errors.append("공연 id 가 겹칩니다")
    last_day = first_day + datetime.timedelta(days=f["dayCount"]) if first_day and isinstance(f.get("dayCount"), int) else None
    by_stage = {}
    for p in performances:
        label = f"{p.get('id')}"
        if p.get("artist") not in artists:
            errors.append(f"{label}: 아티스트 {p.get('artist')} 가 artists 에 없습니다")
        if p.get("stage") not in stages:
            errors.append(f"{label}: 무대 {p.get('stage')} 가 stages 에 없습니다")
        if p.get("state", "scheduled") not in STATES:
            errors.append(f"{label}: state 가 틀렸습니다")
        if not TIME.match(str(p.get("start"))) or not TIME.match(str(p.get("end"))):
            errors.append(f"{label}: 시각은 HH:mm 입니다")
            continue
        try:
            day = datetime.date.fromisoformat(p.get("day", ""))
        except ValueError:
            errors.append(f"{label}: day 는 YYYY-MM-DD 입니다")
            continue
        if first_day and last_day and not first_day <= day <= last_day:
            errors.append(f"{label}: {day} 는 행사 기간 밖입니다")
        start = minutes(p["start"])
        end = minutes(p["end"])
        if end <= start:
            end += 24 * 60
        if not 5 <= end - start <= 6 * 60:
            warnings.append(f"{label}: 공연 길이가 {end - start}분입니다")
        base = (day - first_day).days * 24 * 60 if first_day else 0
        if p.get("state") != "cancelled":
            by_stage.setdefault(p.get("stage"), []).append((base + start, base + end, label))
    for stage, slots in by_stage.items():
        slots.sort()
        for (s1, e1, a), (s2, e2, b) in zip(slots, slots[1:]):
            if s2 < e1:
                overlap = e1 - s2
                message = f"무대 {stage}: {a} 와 {b} 의 시간이 {overlap}분 겹칩니다"
                (warnings if overlap <= MAX_OVERLAP_MINUTES else errors).append(message)
    return errors, warnings
