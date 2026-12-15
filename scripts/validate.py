"""모든 페스티벌을 검사합니다. 오류가 있으면 1로 끝납니다."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from festival_data import check, festival_ids  # noqa: E402


def main():
    failed = False
    for festival_id in festival_ids():
        errors, warnings = check(festival_id)
        for message in errors:
            print(f"오류 {festival_id}: {message}")
        for message in warnings:
            print(f"주의 {festival_id}: {message}")
        failed = failed or bool(errors)
    print("검사 실패" if failed else f"검사 통과: 페스티벌 {len(festival_ids())}개")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
