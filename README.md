기존 `README.md`의 형식을 유지하면서 `scripts/parse_namuwiki.py`와 `data/anime.json` 관련 설명을 반영해 수정한 내용입니다.

```markdown
# Anime Wordle

애니메이션 정보를 바탕으로 정답을 맞히는 웹 기반 Wordle 게임입니다.

나무위키 데이터베이스 덤프(`namu-md.sqlite`)에서 일본 애니메이션 데이터를 추출하여 목록을 구성합니다.

## 주요 기능

* **애니메이션 Wordle 게임플레이**: 사용자가 애니메이션 제목을 입력하면 정답 작품과의 속성(방영 연도, 장르, 제목 글자 수 등)을 비교하여 시각적 힌트를 제공합니다.
* **나무위키 기반 데이터셋 구축**: 로컬 파싱 스크립트(`scripts/parse_namuwiki.py`)를 통해 나무위키 SQLite 덤프에서 일본 애니메이션 정보만 정제하여 `data/anime.json`을 생성합니다.
* **정적 웹 기반 실행**: 별도의 백엔드 서버 없이 `index.html`과 JSON 데이터만으로 가볍게 동작합니다.

## 프로젝트 구조

```text
anime-wordle/
├── .github/
│   └── workflows/
│       └── update.yml        # GitHub Actions 워크플로우
├── data/
│   └── anime.json            # 게임에 사용되는 일본 애니메이션 데이터셋
├── scripts/
│   └── parse_namuwiki.py     # 나무위키 SQLite 덤프 파싱 및 JSON 생성 스크립트
├── .gitignore                # 대용량 SQLite 덤프 파일 제외 설정
├── index.html                # 게임 UI 및 클라이언트 로직 (HTML/CSS/JS)
└── README.md

```

## 코드 및 동작 설명

### 1. 프론트엔드 (`index.html`)

별도의 프레임워크 없이 순수 HTML, CSS, JavaScript로 구현된 단일 페이지 애플리케이션(SPA) 형태입니다.

* **데이터 로드 및 초기화**: 페이지 로드 시 `fetch` API를 사용해 `data/anime.json`을 비동기적으로 불러오며, 게임 시작 시 정답 애니메이션을 선정합니다.
* **애니메이션 검색 및 자동완성**: 사용자가 입력창에 제목을 입력하면 데이터셋에서 일치하는 애니메이션 목록을 실시간으로 필터링하여 드롭다운 형태로 제안합니다.
* **정답 비교 및 힌트 피드백**:
* 사용자가 선택한 애니메이션과 정답 애니메이션의 각 속성을 비교합니다.
* 일치 여부에 따라 색상(예: 일치 시 초록색, 부분 일치 시 노란색, 불일치 시 회색) 및 방향 표시(예: 연도 높음/낮음 화살표) 등으로 직관적인 피드백을 제공합니다.


* **게임 상태 관리**: 남은 시도 횟수 추적, 중복 입력 방지, 정답 맞힘/실패 시 결과 모달(또는 알림) 표시 및 새 게임 시작 기능을 처리합니다.
* **반응형 UI**: PC와 모바일 환경 모두에서 편리하게 플레이할 수 있도록 화면 크기에 맞춘 레이아웃을 제공합니다.

### 2. 데이터 파싱 스크립트 (`scripts/parse_namuwiki.py`)

* 프로젝트 루트에 위치한 나무위키 마크다운 덤프(`namu-md.sqlite`)의 `docs` 테이블을 순회하며 `zlib` 압축 본문을 해제합니다.
* 시스템 문서(`분류:`, `틀:`, `파일:` 등)를 제외하고 `[일본 애니메이션/목록]` 분류가 포함된 문서만 필터링합니다.
* 리다이렉트 문서(`#redirect`/`#넘겨주기`, H1 제목 및 `source` URL 불일치)와 본문 해시(MD5) 및 제목 기준 중복 문서를 제외합니다.
* 문서 제목 뒤의 구분자(`/애니메이션`, `(애니메이션)`, `(TVA)`, `(OVA)` 등)를 정리하고, HTML 표에서 `장르` 배열을, 분류 및 본문에서 방영/개봉 `연도`를 추출합니다. (장르 정보가 없는 문서는 제외)
* 추출된 데이터를 제목순으로 정렬해 순차 `id`와 공백 제외 제목 글자 수(`length`)를 부여한 뒤, 가독성을 위해 작품 1개당 1줄 형식으로 `data/anime.json`에 저장합니다.

### 3. 데이터셋 구조 (`data/anime.json`)

각 애니메이션 항목은 다음 5개 필드로 구성된 JSON 객체 배열로 저장됩니다.

```json
[
  {"id":1,"title":"작품 제목","genres":["장르1","장르2"],"length":4,"year":2026}
]

```

* `id`: 제목순 정렬 후 부여되는 고유 번호 (정수)
* `title`: 구분자가 제거된 애니메이션 제목 (문자열)
* `genres`: HTML 정보 표에서 추출한 장르 목록 (문자열 배열)
* `length`: 공백을 제외한 제목의 글자 수 (정수)
* `year`: 방영 또는 개봉 연도 (정수, 정보가 없는 경우 `null`)

## 로컬 실행 방법

1. 저장소를 클론합니다.
```bash
git clone [https://github.com/hss1967/anime-wordle.git](https://github.com/hss1967/anime-wordle.git)
cd anime-wordle

```


2. 로컬 웹 서버로 `index.html`을 실행합니다. (`fetch`로 `data/anime.json`을 불러오므로 로컬 서버 실행을 권장합니다.)
```bash
# Python 3 사용 시
python -m http.server 8000

```


브라우저에서 `http://localhost:8000`으로 접속합니다.
3. (선택) 애니메이션 데이터를 수동으로 재생성하려면 프로젝트 루트에 `namu-md.sqlite` 파일을 배치한 뒤 스크립트를 실행합니다.
```bash
python scripts/parse_namuwiki.py

```



## 기술 스택

* **Frontend**: HTML5, CSS3, Vanilla JavaScript
* **Data Pipeline**: Python, SQLite
* **CI/CD**: GitHub Actions

```

```