# 디핑북 팀 프로젝트

피그마 시안을 기준으로 만든 Flask + SQLite 반응형 웹사이트입니다. 이미지가 준비되기 전까지 모든 사진 위치는 권장 크기가 표시된 네모 박스로 구성했습니다.

## 실행 방법

1. 폴더를 VS Code 또는 PyCharm으로 엽니다.
2. 터미널에서 `pip install -r requirements.txt`를 입력합니다.
3. `python app.py`를 입력합니다.
4. 브라우저에서 `http://127.0.0.1:5000`으로 접속합니다.

데이터베이스 파일 `dippingbook.db`는 첫 실행 때 자동으로 생성됩니다. 회원가입, 로그인, 좋아요, 댓글이 SQLite에 저장됩니다.

## 이미지 교체 방법

`책 표지 이미지`, `메인 배너 이미지`라고 적힌 박스를 나중에 `<img src="이미지경로" alt="설명">`로 교체하면 됩니다. CSS의 박스 높이와 비율은 그대로 사용할 수 있습니다.

## 나중에 도서 API 연결하기

현재는 임시 책 데이터와 이미지 박스를 사용합니다.

1. 알라딘 또는 교보문고에서 사용할 수 있는 API 키를 확인합니다.
2. 키는 HTML이나 JavaScript에 적지 않고 `.env` 파일에 저장합니다.
3. `book_api_service.py`에서 Python `requests`로 인기 도서 데이터를 받습니다.
4. 제목, 저자, 표지 주소, 설명을 `books` 테이블에 저장합니다.
5. 메인의 `요즘 책장에 오른 책`은 데이터베이스의 인기 도서를 출력합니다.

알라딘 API는 도서 검색과 베스트셀러 목록을 가져오는 용도로 사용할 수 있습니다. 교보문고는 개발할 때 제공되는 API 또는 제휴 조건을 먼저 확인해야 합니다.

## Gemini 쉬운 글 기능 연결하기

1. Google AI Studio에서 Gemini API 키를 발급받습니다.
2. `.env`에 `GEMINI_API_KEY=발급받은키` 형식으로 저장합니다.
3. `gemini_service.py`에 Gemini 요청 코드를 작성합니다.
4. `app.py`에 `/api/books/<book_id>/easy-summary` POST 주소를 추가합니다.
5. 도서 상세의 버튼이 이 주소를 호출하고 결과를 `.easy-result`에 표시하도록 연결합니다.

API 키는 GitHub에 올리면 안 됩니다. `.gitignore`에 `.env`가 포함되어 있습니다.

```text
dippingbook/
├── app.py
├── book_api_service.py   # 알라딘·교보문고 도서 데이터
├── gemini_service.py     # Gemini 쉬운 글 변환
├── schema.sql
├── .env                  # 실제 API 키, GitHub 업로드 금지
├── templates/
└── static/
```
