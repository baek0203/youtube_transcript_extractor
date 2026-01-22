# YouTube Transcript Viewer

YouTube 영상의 자막을 30초 단위로 세그먼트화하여 보여주는 Chrome 확장 프로그램입니다.

## 기능

- 자동 자막 추출 (yt-dlp 기반)
- ~30초 단위 자연스러운 세그먼트 분할
- 현재 재생 위치 하이라이트 및 자동 스크롤
- 세그먼트 클릭 시 해당 시간으로 이동
- 한국어 번역 (Google Translate API)
- 전체 자막 복사

## 설치

### 1. 의존성 설치

```bash
pip install yt-dlp webvtt-py
```

### 2. Chrome 확장 프로그램 설치

1. Chrome에서 `chrome://extensions` 접속
2. "개발자 모드" 활성화
3. "압축해제된 확장 프로그램을 로드합니다" 클릭
4. `chrome_extension` 폴더 선택

### 3. 서버 실행

```bash
cd chrome_extension
python -B server.py
```

> `-B` 플래그는 `__pycache__` 폴더 생성을 방지합니다.

## 사용법

1. 서버 실행 (`python -B server.py`)
2. YouTube 영상 페이지 접속
3. 우측 사이드바에 AI Transcript 패널 자동 표시
4. 버튼 기능:
   - 🌐 : 한국어 번역 (첫 클릭 시 번역 로딩, 이후 토글)
   - 📋 : 전체 자막 클립보드 복사

## 파일 구조

```
chrome_extension/
├── manifest.json    # Chrome 확장 프로그램 설정
├── content.js       # 프론트엔드 (YouTube 페이지에 주입)
├── styles.css       # UI 스타일
├── server.py        # 백엔드 서버 (자막 추출 + 번역)
└── README.md
```

## API

### GET /transcript

자막 세그먼트 추출

**Parameters:**
- `v` (required): YouTube 비디오 ID
- `translate` (optional): `true`면 한국어 번역 포함

**Example:**
```bash
curl "http://localhost:5555/transcript?v=dQw4w9WgXcQ"
curl "http://localhost:5555/transcript?v=dQw4w9WgXcQ&translate=true"
```

**Response:**
```json
{
  "segments": [
    {
      "start": 0.0,
      "end": 28.5,
      "text": "...",
      "text_ko": "..."
    }
  ]
}
```

## 라이선스

MIT
