# Anime Wordle

애니메이션 정보를 바탕으로 정답을 맞히는 웹 기반 Wordle 게임입니다.

애니시아(Anissia) 데이터를 자동 수집하여 최신 애니메이션 목록을 유지합니다.

## 주요 기능

* **애니메이션 Wordle 게임플레이**: 사용자가 애니메이션 제목을 입력하면 정답 작품과의 속성(방영 연도, 분기, 장르 등)을 비교하여 시각적 힌트를 제공합니다.
* **자동 데이터 업데이트**: GitHub Actions를 통해 정기적으로 애니메이션 데이터를 수집하고 `data/anime.json`을 최신 상태로 갱신합니다.
* **정적 웹 기반 실행**: 별도의 백엔드 서버 없이 `index.html`과 JSON 데이터만으로 가볍게 동작합니다.

## 프로젝트 구조

```text
anime-wordle/
├── .github/
│   └── workflows/
│       └── update.yml        # 데이터 자동 업데이트용 GitHub Actions 워크플로우
├── data/
│   └── anime.json            # 게임에 사용되는 애니메이션 데이터셋
├── scripts/
│   └── fetch_anissia.py      # 애니시아(Anissia) 데이터 수집 및 JSON 생성 스크립트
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

### 2. 데이터 수집 스크립트 (`scripts/fetch_anissia.py`)

* 애니시아(Anissia) API 또는 웹 페이지에서 애니메이션 정보를 수집합니다.
* 수집한 데이터를 게임에 필요한 필드(예: 제목, 방영 분기, 장르 등)로 정제하여 `data/anime.json`에 저장합니다.

### 3. 자동화 워크플로우 (`.github/workflows/update.yml`)

* 정기적인 스케줄(예: 매일/매주 특정 시간)에 따라 `scripts/fetch_anissia.py`를 자동 실행합니다.
* `data/anime.json`에 변경 사항이 생기면 자동으로 커밋 및 푸시하여 최신 데이터를 유지합니다.

## 로컬 실행 방법

1. 저장소를 클론합니다.

   ```bash
   git clone https://github.com/hss1967/anime-wordle.git
   cd anime-wordle
   ```

2. 로컬 웹 서버로 `index.html`을 실행합니다. (`fetch`로 `data/anime.json`을 불러오므로 로컬 서버 실행을 권장합니다.)

   ```bash
   # Python 3 사용 시
   python -m http.server 8000
   ```

   브라우저에서 `http://localhost:8000`으로 접속합니다.

3. (선택) 애니메이션 데이터를 수동으로 업데이트하려면 스크립트를 실행합니다.

   ```bash
   python scripts/fetch_anissia.py
   ```

## 기술 스택

* **Frontend**: HTML5, CSS3, Vanilla JavaScript
* **Data Pipeline**: Python
* **CI/CD**: GitHub Actions