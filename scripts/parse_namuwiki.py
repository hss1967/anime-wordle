import sqlite3
import zlib
import json
import html
import hashlib
import re
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "namu-md.sqlite")
OUTPUT_PATH = os.path.join(BASE_DIR, "data", "anime.json")

# 일본 애니메이션 여부 확인 (분류 영역에 '일본 애니메이션' 포함)
JP_ANIME_PATTERN = re.compile(r'\[[^\]]*일본 애니메이션[^\]]*\]')

# 연도 추출 (분류에서 우선 탐색, 없으면 본문 표에서 탐색)
YEAR_CAT_PATTERN = re.compile(r'\[(\d{4})년[^\]]*애니메이션[^\]]*\]')
YEAR_BODY_PATTERN = re.compile(r'(?:방영|개봉|공개|발매)[^0-9]{0,20}(19\d{2}|20\d{2})년')

# 문서 내 H1 제목 추출 (리다이렉트 판별용)
H1_PATTERN = re.compile(r'^#\s+(.+)$', re.MULTILINE)

# HTML 표에서 '장르' 셀 바로 다음 <td> 안의 내용 추출
GENRE_TD_PATTERN = re.compile(
    r'<td[^>]*>(?:(?!</td>).)*?장르(?:(?!</td>).)*?</td>\s*<td[^>]*>(.*?)</td>',
    re.DOTALL
)

# 제목 뒤 구분자 제거 (예: "스킵과 로퍼(애니메이션)", "장송의 프리렌/애니메이션")
TITLE_SUFFIX_PATTERN = re.compile(
    r'(?:/애니메이션|\s*\((?:애니메이션|TVA|극장판 애니메이션|OVA|웹 애니메이션)\))$'
)

# 제외할 나무위키 시스템 네임스페이스
EXCLUDE_NAMESPACES = ("분류:", "틀:", "파일:", "나무위키:", "사용자:", "더미:", "위키운영:")

def extract_genres(text):
    """HTML 표에서 '장르' 항목을 찾아 문자열 배열로 반환합니다."""
    match = GENRE_TD_PATTERN.search(text)
    if not match:
        return []

    raw = match.group(1)
    raw = re.sub(r'<br\s*/?>', ',', raw, flags=re.IGNORECASE)
    raw = re.sub(r'<[^>]+>', '', raw)
    raw = html.unescape(raw)
    raw = re.sub(r'\[[^\]]*\]', '', raw)

    genres = [g.strip() for g in re.split(r'[,/·\n]', raw) if g.strip()]
    genres = [g for g in genres if len(g) <= 15]
    return genres

def get_body_hash(text):
    """본문 내용 해시로 제목만 다른 중복/리다이렉트 문서 판별"""
    idx = text.find("분류")
    body_sample = text[idx:idx + 1500] if idx != -1 else text[300:1800]
    return hashlib.md5(body_sample.encode("utf-8", errors="ignore")).hexdigest()

def is_valid_anime_title(raw_title):
    """시스템 문서와 불필요한 하위 문서(등장인물, 줄거리 등)를 걸러냅니다."""
    if raw_title.startswith(EXCLUDE_NAMESPACES):
        return False
    if "/" in raw_title:
        # '/애니메이션'으로 끝나는 경우만 허용 (Fate/stay night처럼 슬래시가 제목 일부인 경우도 대비)
        parts = raw_title.split("/")
        # 3단계 이상 하위 문서(예: A/애니메이션/등장인물) 제외
        if len(parts) > 2:
            return False
        # 흔한 하위 문서명 제외
        sub = parts[1].strip()
        bad_subs = ("등장인물", "줄거리", "에피소드", "비판", "평가", "논란", "음악", "OST", "설정", "목록", "미디어 믹스", "극장판", "OVA", "1기", "2기", "3기", "4기")
        if sub in bad_subs or sub.startswith(("등장인물", "에피소드", "사운드트랙")):
            return False
    return True

def parse_sqlite():
    if not os.path.exists(DB_PATH):
        print(f"오류: '{DB_PATH}' 파일이 현재 경로에 없습니다.")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    print("전체 문서를 순회하며 일본 애니메이션 정보를 추출합니다...")
    cursor.execute("SELECT title, md FROM docs")

    results = []
    seen_titles = set()
    seen_hashes = set()
    stats = {"checked": 0, "jp_matched": 0, "skip_redirect": 0, "skip_dup": 0, "skip_no_genre": 0}

    for raw_title, md_raw in cursor:
        stats["checked"] += 1
        if stats["checked"] % 50000 == 0:
            print(f"진행 중: {stats['checked']:,}개 확인 / {len(results):,}개 추출됨")

        if not raw_title or not md_raw:
            continue

        if not is_valid_anime_title(raw_title):
            continue

        try:
            text = zlib.decompress(md_raw).decode("utf-8") if isinstance(md_raw, bytes) else str(md_raw)
        except Exception:
            continue

        head = text[:3500]
        # 1. 일본 애니메이션 분류 확인
        if not JP_ANIME_PATTERN.search(head):
            continue
        stats["jp_matched"] += 1

        # 2. H1 제목과 문서 제목이 다르면 리다이렉트 문서로 제외
        h1_match = H1_PATTERN.search(text[:1000])
        if h1_match and h1_match.group(1).strip() != raw_title.strip():
            stats["skip_redirect"] += 1
            continue

        title = TITLE_SUFFIX_PATTERN.sub("", raw_title).strip()
        if not title or title in seen_titles:
            stats["skip_dup"] += 1
            continue

        # 3. 본문 해시 비교로 이름은 다르지만 내용이 같은 문서 제외
        body_hash = get_body_hash(text)
        if body_hash in seen_hashes:
            stats["skip_dup"] += 1
            continue

        # 4. 장르 추출 (탐색 범위 30000자로 확대)
        genres = extract_genres(text[:30000])
        if not genres:
            stats["skip_no_genre"] += 1
            continue

        # 5. 연도 추출 (분류 우선 -> 없으면 본문 표 -> 없으면 None)
        year_match = YEAR_CAT_PATTERN.search(head) or YEAR_BODY_PATTERN.search(text[:15000])
        year = int(year_match.group(1)) if year_match else None

        length = len(re.sub(r'\s+', '', title))

        seen_titles.add(title)
        seen_hashes.add(body_hash)
        results.append({
            "title": title,
            "genres": genres,
            "length": length,
            "year": year
        })

    conn.close()

    results.sort(key=lambda x: x["title"])
    final_data = [
        {
            "id": idx,
            "title": item["title"],
            "genres": item["genres"],
            "length": item["length"],
            "year": item["year"]
        }
        for idx, item in enumerate(results, start=1)
    ]

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write("[\n")
        for i, item in enumerate(final_data):
            comma = "," if i < len(final_data) - 1 else ""
            line = json.dumps(item, ensure_ascii=False, separators=(",", ":"))
            f.write(f"  {line}{comma}\n")
        f.write("]\n")

    print("=" * 50)
    print(f"완료: 총 {len(final_data):,}개 저장됨 -> '{OUTPUT_PATH}'")
    print(f"[통계] 일본 애니 분류 일치: {stats['jp_matched']:,}개")
    print(f"  - 리다이렉트 제외: {stats['skip_redirect']:,}개")
    print(f"  - 제목/내용 중복 제외: {stats['skip_dup']:,}개")
    print(f"  - 장르 정보 없음 제외: {stats['skip_no_genre']:,}개")
    print("=" * 50)

if __name__ == "__main__":
    parse_sqlite()