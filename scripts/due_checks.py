"""지금 공식 출처를 다시 볼 페스티벌을 고릅니다. 예약 작업이 3시간마다 이것을 돌립니다.

- 행사 기간(첫날 전날부터 마지막 날까지): 매번
- 첫날 14일 전부터: 하루 한 번(한국 시각 9시 회차)
- 그 밖에 아직 안 끝난 페스티벌: 주 1회(월요일 9시 회차)
- 끝난 페스티벌: 끝난 뒤 7일 동안 하루 한 번(바뀐 타임테이블, 취소 반영), 그 뒤로는 보지 않음

    python3 scripts/due_checks.py [--now 2026-12-17T09:00+09:00]
"""
import argparse
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from festival_data import festival_ids, load  # noqa: E402

SEOUL = datetime.timezone(datetime.timedelta(hours=9))
DAILY_HOUR = 9


def reason(festival, now):
    first = datetime.date.fromisoformat(festival["firstDay"])
    last = first + datetime.timedelta(days=festival["dayCount"] - 1)
    today = now.date()
    is_daily_slot = DAILY_HOUR <= now.hour < DAILY_HOUR + 3
    if first - datetime.timedelta(days=1) <= today <= last:
        return "행사 기간"
    if today < first and (first - today).days <= 14 and is_daily_slot:
        return "첫날 14일 전부터"
    if today < first and today.weekday() == 0 and is_daily_slot:
        return "주 1회"
    if last < today <= last + datetime.timedelta(days=7) and is_daily_slot:
        return "끝난 뒤 7일"
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--now")
    args = parser.parse_args()
    now = datetime.datetime.fromisoformat(args.now).astimezone(SEOUL) if args.now else datetime.datetime.now(SEOUL)
    due = []
    for festival_id in festival_ids():
        festival = load(festival_id)
        why = reason(festival, now)
        if why:
            due.append({"id": festival_id, "name": festival["name"], "reason": why, "sources": festival.get("sources", [])})
    print(json.dumps({"now": now.isoformat(timespec="minutes"), "due": due}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
