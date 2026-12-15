# Festband 데이터

Festband 앱에 나가는 페스티벌 정보, 라인업, 타임테이블, 포스터, 현장 지도를 모아 둔 저장소입니다. 여기서 `main`에 합친 내용이 앱에 그대로 나갑니다.

- 데이터 보기: https://teamentry.github.io/festival-data/
- 앱이 받는 주소: https://teamentry.github.io/festival-data/api/v1/index.json

## 흐름

1. 공식 발표가 바뀌면 브랜치에서 `festivals/<id>/festival.json`을 고치고 PR을 엽니다.
2. PR마다 「데이터 검사」가 돌아 형식, 무대 시간 겹침, 행사 기간 밖 공연, 빠진 그림을 잡습니다.
3. 사람이 PR의 바뀐 줄과 출처를 보고 합칩니다.
4. `main`에 합치면 「앱에 반영」이 사이트와 앱용 파일을 만들어 GitHub Pages에 올립니다. 앱은 다음에 켤 때 바뀐 페스티벌만 받습니다.

데이터를 고치는 규칙은 [UPDATING.md](UPDATING.md)에 있습니다.

## 폴더

| 위치 | 담는 것 |
|---|---|
| `festivals/<id>/festival.json` | 페스티벌 하나의 정보, 무대, 아티스트, 공연 |
| `festivals/<id>/poster.jpg`, `lineup.jpg`, `site-map.jpg` | 공식 포스터, 라인업 포스터, 현장 지도 |
| `scripts/validate.py` | 검사 |
| `scripts/build.py` | `_site/`에 사이트와 `api/v1`을 만듦 |

## 직접 돌리기

```bash
python3 scripts/validate.py
python3 scripts/build.py
```
