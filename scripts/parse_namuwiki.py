import sqlite3
import zlib
import json
import html
import hashlib
import urllib.parse
import re
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "namu-md.sqlite")
OUTPUT_PATH = os.path.join(BASE_DIR, "data", "anime.json")

# 정확히 '일본 애니메이션/목록' 분류가 포함된 문서만 허용
TARGET_CAT_PATTERN = re.compile(r'\[일본 애니메이션/목록\]')

# 연도 추출 (분류 우선 -> 없으면 본문 표)
YEAR_CAT_PATTERN = re.compile(r'\[(\d{4})년[^\]]*애니메이션\]')
YEAR_BODY_PATTERN = re.compile(r'(?:방영|개봉|공개|발매)[^0-9]{0,20}(19\d{2}|20\d{2})년')

# 리다이렉트 판별용 패턴
H1_PATTERN = re.compile(r'^#\s+(.+)$', re.MULTILINE)
SOURCE_URL_PATTERN = re.compile(r'^source:\s*"https://namu\.wiki/w/([^"]+)"', re.MULTILINE)
DIRECT_REDIRECT_PATTERN = re.compile(r'^#(?:redirect|넘겨주기)\b', re.IGNORECASE | re.MULTILINE)

# HTML 표에서 '장르' 셀 바로 다음 <td> 안의 내용 추출
GENRE_TD_PATTERN = re.compile(
    r'<td[^>]*>(?:(?!</td>).)*?장르(?:(?!</td>).)*?</td>\s*<td[^>]*>(.*?)</td>',
    re.DOTALL
)

# 제목 뒤 구분자 제거
TITLE_SUFFIX_PATTERN = re.compile(
    r'(?:/애니메이션|\s*\((?:애니메이션|TVA|극장판 애니메이션|OVA|웹 애니메이션)\))$'
)

# 제외할 나무위키 시스템 네임스페이스
EXCLUDE_NAMESPACES = ("분류:", "틀:", "파일:", "나무위키:", "사용자:", "더미:", "위키운영:")

def is_redirect(raw_title, head):
    """실제 리다이렉트 문서만 판별합니다."""
    top = head[:1200]

    # 1. #redirect / #넘겨주기 문법으로 시작하는 경우
    if DIRECT_REDIRECT_PATTERN.search(top):
        return True

    # 2. 문서 내 H1 제목이 DB 제목과 다르면 리다이렉트
    h1_match = H1_PATTERN.search(top)
    if h1_match and h1_match.group(1).strip() != raw_title.strip():
        return True

    # 3. source URL의 디코딩된 문서명이 DB 제목과 다르면 리다이렉트
    src_match = SOURCE_URL_PATTERN.search(top)
    if src_match:
        decoded_src = urllib.parse.unquote(src_match.group(1)).strip()
        if decoded_src != raw_title.strip():
            return True

    return False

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
    """본문 내용 해시로 제목만 다른 중복 문서 판별"""
    idx = text.find("분류")
    body_sample = text[idx:idx + 1500] if idx != -1 else text[300:1800]
    return hashlib.md5(body_sample.encode("utf-8", errors="ignore")).hexdigest()

def parse_sqlite():
    if not os.path.exists(DB_PATH):
        print(f"오류: '{DB_PATH}' 파일이 현재 경로에 없습니다.")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    print("'분류:일본 애니메이션/목록' 문서를 추출합니다...")
    cursor.execute("SELECT title, md FROM docs")

    results = []
    seen_titles = set()
    seen_hashes = set()
    stats = {
        "checked": 0,
        "matched": 0,
        "skip_redirect": 0,
        "skip_dup": 0,
        "skip_no_genre": 0
    }

    for raw_title, md_raw in cursor:
        stats["checked"] += 1
        if stats["checked"] % 50000 == 0:
            print(f"진행 중: {stats['checked']:,}개 확인 / {len(results):,}개 추출됨")

        if not raw_title or not md_raw or raw_title.startswith(EXCLUDE_NAMESPACES):
            continue

        try:
            text = zlib.decompress(md_raw).decode("utf-8") if isinstance(md_raw, bytes) else str(md_raw)
        except Exception:
            continue

        head = text[:3500]
        # 1. 정확히 [일본 애니메이션/목록] 분류가 있는 문서만 통과
        if not TARGET_CAT_PATTERN.search(head):
            continue
        stats["matched"] += 1

        # 2. 리다이렉트 제외
        if is_redirect(raw_title, head):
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

        # 4. 장르 추출
        genres = extract_genres(text[:30000])
        if not genres:
            stats["skip_no_genre"] += 1
            continue

        # 5. 연도 추출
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
    print(f"[통계] '일본 애니메이션/목록' 분류 일치: {stats['matched']:,}개")
    print(f"  - 리다이렉트 제외: {stats['skip_redirect']:,}개")
    print(f"  - 제목/내용 중복 제외: {stats['skip_dup']:,}개")
    print(f"  - 장르 정보 없음 제외: {stats['skip_no_genre']:,}개")
    print("=" * 50)

if __name__ == "__main__":
    parse_sqlite()