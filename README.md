# 디핑북 팀 프로젝트

Flask와 SQLite로 만든 초보자용 팀 프로젝트입니다. API 키가 없어도 예시 도서가 보여서 화면과 클릭 기능을 먼저 확인할 수 있습니다.

메인의 큰 배너만 어두운 색을 사용하고, 나머지 콘텐츠 화면은 흰색과 연한 크림색으로 구성했습니다. 검색·영상·책·댓글·지도 기능에는 알아보기 쉬운 아이콘을 넣었습니다.

## 1. 실행하기

```bash
pip install -r requirements.txt
python app.py
```

브라우저에서 `http://127.0.0.1:5000`으로 접속합니다.

처음 실행할 때 `dippingbook.db`가 자동으로 만들어집니다. 다른 컴퓨터의
`.venv`와 `dippingbook.db`는 복사하지 말고 각 컴퓨터에서 새로 생성하세요.

## 2. API 키 넣기

1. `.env.example` 파일을 복사합니다.
2. 복사한 파일 이름을 `.env`로 바꿉니다.
3. 발급받은 키를 입력합니다.

```text
SECRET_KEY=원하는_문자열
FLASK_DEBUG=0
ALADIN_TTB_KEY=알라딘에서_발급받은_TTB키
GEMINI_API_KEY=Google_AI_Studio에서_발급받은_키
GEMINI_MODEL=gemini-3.5-flash-lite
HF_TOKEN=Hugging_Face에서_발급받은_토큰
HF_FLUX_MODEL=black-forest-labs/FLUX.1-schnell
```

키는 HTML이나 JavaScript에 넣지 않습니다. `.env`는 GitHub에도 올리지 않습니다.

## 3. 기능 위치

- 메인 베스트셀러 TOP 10: `book_api_service.py`의 `get_bestsellers()`
- 도서 검색과 장르 목록: `book_api_service.py`의 `get_books()`
- 도서 상세: `book_api_service.py`의 `get_book()`
- 쉬운 글·FLUX용 이미지 프롬프트: `gemini_service.py`
- FLUX 분위기 이미지 생성: `flux_service.py`
- 화면 주소와 회원·커뮤니티 저장: `app.py`
- 공통 디자인: `static/css/style.css`
- 클릭·팝업 기능: `static/js/main.js`

## 4. 메인 장르별 도서 8개 영상 넣기

완성된 영상 이름을 아래처럼 맞춰 `static/videos` 폴더에 넣습니다.

```text
book1.mp4
book2.mp4
book3.mp4
book4.mp4
book5.mp4
book6.mp4
book7.mp4
book8.mp4
```

메인 화면의 첫 번째 책은 `book1.mp4`, 두 번째 책은 `book2.mp4`가 열립니다. 표지 색상과 제목은 `templates/index.html`에서 바꿀 수 있습니다.

## 5. 페이지 주소

| 페이지 | 주소 |
|---|---|
| 메인 | `/` |
| 소개 | `/about` |
| 도서 프리뷰·검색 결과 | `/books` |
| 장르 선택 예시 | `/books?genre=소설` |
| 검색 예시 | `/books?q=한강` |
| 도서 상세 | `/book/책ISBN` |
| 내 근처 도서 찾기 | `/nearby` |
| 마이페이지 | `/mypage` |
| 북 커뮤니티 | `/community` |
| 회원가입 | `/signup` |
| 로그인 | `/login` |

## 6. 알아둘 점

- API 키가 없거나 외부 API 연결이 실패하면 예시 책 12권을 보여줍니다.
- 실제 서비스로 공개하기 전에는 개인정보 처리, 보안, 오류 처리, API 이용 조건을 추가로 점검해야 합니다.
- 알라딘 표지는 원본 비율을 유지해 표시하므로 카드 안에 약간의 여백이 생길 수 있습니다.
- 회원가입 인증번호는 수업용 현재 버전에는 넣지 않았습니다. 실제 이메일 인증을 하려면 메일 발송 서비스와 인증번호 저장·만료 기능이 더 필요합니다.
- 제미나이는 쉬운 글과 이미지용 영어 프롬프트를 만들고, Hugging Face FLUX가 분위기 이미지를 생성합니다.
- 한 번 생성한 결과는 DB와 `static/generated`에 저장되어 같은 책에서 무료 사용량을 반복 소비하지 않습니다.
- Hugging Face 무료 크레딧이 끝나면 쉬운 글은 표시되지만 이미지는 생성되지 않을 수 있습니다.
- 새 Gemini `AQ.` 인증키는 `x-goog-api-key` 헤더 방식으로 처리합니다.
- 커뮤니티 좋아요는 로그인 사용자별로 한 번만 저장되며 다시 누르면 취소됩니다.
- `FLASK_DEBUG=1`은 개발 중에만 사용하고 제출·배포할 때는 `0`으로 유지합니다.
- 내 근처 도서 찾기는 브라우저 위치 권한과 OpenStreetMap의 공개 장소 데이터를 사용합니다. `localhost`에서 실행하고 위치 권한을 허용해야 합니다.
- 로그인하면 헤더의 마이페이지에서 작성한 글·댓글·좋아요 수를 확인할 수 있습니다.
