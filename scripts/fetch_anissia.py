# import json
# import os
# import time
# import urllib.request

# HEADERS = {"User-Agent": "AnimeWordleBot/1.0 (Non-commercial fan project)"}


# def fetch_json(url, retries=3):
#     for attempt in range(retries):
#         try:
#             req = urllib.request.Request(url, headers=HEADERS)
#             with urllib.request.urlopen(req, timeout=15) as res:
#                 return json.loads(res.read().decode("utf-8"))
#         except Exception as e:
#             if attempt == retries - 1:
#                 raise e
#             time.sleep(1.5)


# def add_item(anime_map, item):
#     anime_no = item.get("animeNo")
#     title = (item.get("subject") or "").strip()
#     genres_raw = (item.get("genres") or "").strip()
#     start_date = (item.get("startDate") or "").strip()

#     if not anime_no or not title or not genres_raw:
#         return

#     genres = [g.strip() for g in genres_raw.split(",") if g.strip()]
#     year = int(start_date[:4]) if len(start_date) >= 4 and start_date[:4].isdigit() else None
#     clean_len = len(title.replace(" ", ""))

#     anime_map[anime_no] = {
#         "id": anime_no,
#         "title": title,
#         "genres": genres,
#         "length": clean_len,
#         "year": year,
#     }


# def main():
#     anime_map = {}

#     # 1) 현재 방영/편성표 작품 수집 (일~토: 0~6, 외: 7, 신작: 8)
#     for week in range(9):
#         try:
#             res = fetch_json(f"https://api.anissia.net/anime/schedule/{week}")
#             for item in res.get("data", []):
#                 add_item(anime_map, item)
#             time.sleep(0.3)
#         except Exception as e:
#             print(f"schedule/{week} 오류:", e)

#     # 2) 전체 애니메이션 목록 끝까지 수집
#     page = 0
#     while True:
#         try:
#             res = fetch_json(f"https://api.anissia.net/anime/list/{page}")
#             data = res.get("data") or {}
#             content = data.get("content") or []

#             if not content:
#                 break

#             for item in content:
#                 add_item(anime_map, item)

#             if page % 20 == 0:
#                 print(f"{page}페이지 수집 완료 (누적 {len(anime_map)}개)")

#             # API 응답에 마지막 페이지 여부가 있으면 즉시 종료
#             if data.get("last") is True:
#                 break

#             page += 1
#             time.sleep(0.4)  # 애니시아 서버 부하 방지
#         except Exception as e:
#             print(f"list/{page} 오류로 수집 중단:", e)
#             break

#     os.makedirs("data", exist_ok=True)
#     result = sorted(anime_map.values(), key=lambda x: x["title"])

#     # 브라우저 로딩 속도를 위해 공백 없이 압축 저장
#     with open("data/anime.json", "w", encoding="utf-8") as f:
#         json.dump(result, f, ensure_ascii=False, separators=(",", ":"))

#     print(f"총 {len(result)}개 애니메이션 저장 완료")


# if __name__ == "__main__":
#     main()