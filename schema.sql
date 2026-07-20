CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL, password TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS books (id INTEGER PRIMARY KEY, title TEXT NOT NULL, author TEXT NOT NULL, genre TEXT NOT NULL, description TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS likes (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, book_id INTEGER NOT NULL, UNIQUE(user_id, book_id));
CREATE TABLE IF NOT EXISTS comments (id INTEGER PRIMARY KEY AUTOINCREMENT, book_id INTEGER NOT NULL, user_id INTEGER NOT NULL, nickname TEXT NOT NULL, content TEXT NOT NULL, created_at DATETIME DEFAULT CURRENT_TIMESTAMP);
INSERT OR IGNORE INTO books VALUES
(1,'바다의 기억','한지음','소설','잊고 있던 여름의 바다로 돌아가는 따뜻한 이야기입니다.'),
(2,'프로젝트 헤일메리','앤디 위어','소설','우주에서 시작되는 흥미진진한 과학 이야기입니다.'),
(3,'긴긴밤','루리','에세이','서로에게 힘이 되어 주는 존재들의 이야기입니다.'),
(4,'괴테는 모든 것을 말했다','조성기','에세이','일상 속 문장으로 만나는 잔잔한 기록입니다.'),
(5,'아무리 화가 나도','한지음','자기계발','마음을 다독이고 감정을 돌보는 방법을 담았습니다.'),
(6,'여름은 오래 그곳에 남아','마쓰이에 마사시','소설','여름의 공간과 사람을 천천히 그려낸 소설입니다.'),
(7,'마음의 온도','김다온','시','하루 끝에 읽기 좋은 짧은 문장을 모았습니다.'),
(8,'작은 여행의 시작','박소영','여행','가까운 동네부터 발견하는 여행 안내서입니다.');
