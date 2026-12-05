import sqlite3
import zlib
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "namu-md.sqlite")

def check_sample():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # 제목으로 애니메이션 문서 1개 바로 조회 (압축 해제 전이므로 title로 검색)
    cursor.execute("""
        SELECT title, md 
        FROM docs 
        WHERE title LIKE '%(애니메이션)' 
          AND title NOT LIKE '%/%'
        LIMIT 1
    """)
    row = cursor.fetchone()
    conn.close()

    if not row:
        print("문서를 찾지 못했습니다.")
        return

    title, md_raw = row
    # zlib 압축 해제
    md_text = zlib.decompress(md_raw).decode("utf-8") if isinstance(md_raw, bytes) else str(md_raw)

    print("=" * 50)
    print(f"[TITLE] {title}")
    print("=" * 50)
    print(f"[MD 앞부분 1500자]\n{md_text[:1500]}")
    print("=" * 50)
    print(f"[MD 뒷부분 500자]\n{md_text[-500:]}")
    print("=" * 50)

if __name__ == "__main__":
    check_sample()