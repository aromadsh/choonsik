-- SQLite3 전용 설정: 외래키 제약조건 활성화
PRAGMA foreign_keys = ON;

BEGIN TRANSACTION;


-- 1. 사용자 정보 테이블
CREATE TABLE users (
    user_id INTEGER PRIMARY KEY,
    user_pseudo_id TEXT NOT NULL UNIQUE,
    first_seen_at TEXT NOT NULL,
    country TEXT
);


-- 2. 세션 정보 테이블
CREATE TABLE sessions (
    session_id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    ga_session_id INTEGER NOT NULL,
    session_start_at TEXT NOT NULL,
    source TEXT NOT NULL,
    medium TEXT NOT NULL,
    campaign TEXT,
    device_category TEXT NOT NULL,

    FOREIGN KEY (user_id)
        REFERENCES users(user_id),

    UNIQUE (user_id, ga_session_id)
);


-- 3. 이벤트 정보 테이블
CREATE TABLE events (
    event_id INTEGER PRIMARY KEY,
    session_id INTEGER NOT NULL,
    event_name TEXT NOT NULL,
    event_timestamp TEXT NOT NULL,
    page_location TEXT,
    transaction_id TEXT UNIQUE,

    FOREIGN KEY (session_id)
        REFERENCES sessions(session_id)
);


-- 4. 의류 상품 정보 테이블
CREATE TABLE products (
    product_id INTEGER PRIMARY KEY,
    item_id TEXT NOT NULL UNIQUE,
    item_name TEXT NOT NULL,
    item_category TEXT NOT NULL,
    item_brand TEXT NOT NULL,
    price INTEGER NOT NULL CHECK (price >= 0)
);


-- 5. 이벤트별 상품 정보 테이블
CREATE TABLE event_items (
    event_item_id INTEGER PRIMARY KEY,
    event_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    item_price INTEGER NOT NULL CHECK (item_price >= 0),

    FOREIGN KEY (event_id)
        REFERENCES events(event_id),

    FOREIGN KEY (product_id)
        REFERENCES products(product_id)
);


COMMIT;