-- 의류 이커머스 GA4 데이터 분석
-- SQLite3 핵심 SQL 쿼리 15개 (간단 버전)

-- SQLite3 전용: 외래키 활성화
PRAGMA foreign_keys = ON;


-- 1. 기본 조회 (4개)

-- Query 01. 구매 이벤트 조회
SELECT event_id, session_id, event_name, transaction_id, event_timestamp
FROM events
WHERE event_name = 'purchase'
ORDER BY event_timestamp ASC;

-- Query 02. 모바일 방문 세션 조회
SELECT session_id, user_id, source, medium, device_category
FROM sessions
WHERE device_category = 'mobile'
ORDER BY session_id ASC;

-- Query 03. 상의 카테고리 상품 조회
SELECT item_id, item_name, item_category, price
FROM products
WHERE item_category = 'TOP'
ORDER BY price ASC;

-- Query 04. 가격이 높은 상품 5개 조회
SELECT item_id, item_name, item_category, price
FROM products
ORDER BY price DESC
LIMIT 5;


-- 2. 조인 (4개)

-- Query 05. 사용자별 방문 세션 조회
SELECT u.user_id, u.user_pseudo_id, s.session_id, s.source, s.medium
FROM users AS u
INNER JOIN sessions AS s ON u.user_id = s.user_id
ORDER BY u.user_id, s.session_id;

-- Query 06. 상품 상세 조회 이벤트의 상품 정보 확인
SELECT e.event_id, e.session_id, ei.product_id, ei.item_price
FROM events AS e
INNER JOIN event_items AS ei ON e.event_id = ei.event_id
WHERE e.event_name = 'view_item'
ORDER BY e.event_id;

-- Query 07. 구매 이벤트별 유입 경로 조회
SELECT e.transaction_id, s.source, s.medium
FROM events AS e
INNER JOIN sessions AS s ON e.session_id = s.session_id
WHERE e.event_name = 'purchase'
ORDER BY e.transaction_id;

-- Query 08. 상품 이벤트 기록이 없는 상품 조회
SELECT p.item_id, p.item_name, p.item_category
FROM products AS p
LEFT JOIN event_items AS ei ON p.product_id = ei.product_id
WHERE ei.event_item_id IS NULL
ORDER BY p.product_id;


-- 3. 집계 (3개)

-- Query 09. 유입 경로별 방문 세션 수 조회
SELECT source, COUNT(*) AS session_count
FROM sessions
GROUP BY source
ORDER BY session_count DESC, source ASC;

-- Query 10. 카테고리별 판매 수량 및 상품 매출 조회
SELECT p.item_category,
       SUM(ei.quantity) AS total_quantity,
       SUM(ei.quantity * ei.item_price) AS revenue
FROM events AS e
INNER JOIN event_items AS ei ON e.event_id = ei.event_id
INNER JOIN products AS p ON ei.product_id = p.product_id
WHERE e.event_name = 'purchase'
GROUP BY p.item_category
ORDER BY revenue DESC;

-- Query 11. 카테고리별 평균 상품 가격 조회
SELECT item_category, AVG(price) AS avg_price
FROM products
GROUP BY item_category
ORDER BY avg_price DESC;


-- 4. 서브쿼리 (1개)

-- Query 12. 구매 이벤트가 발생하지 않은 세션 조회
SELECT session_id, user_id, source
FROM sessions
WHERE session_id NOT IN (
    SELECT session_id
    FROM events
    WHERE event_name = 'purchase'
)
ORDER BY session_id;


-- 5. 데이터 수정 및 삭제 (2개)

-- Query 13. 롱 패딩 가격을 189000원으로 변경하고 확인
-- 반복 실행을 위해 ROLLBACK으로 원본 복구
BEGIN TRANSACTION;

SELECT 'before' AS stage, item_id, item_name, price
FROM products
WHERE item_id = 'P012';

UPDATE products
SET price = 189000
WHERE item_id = 'P012';

SELECT 'after' AS stage, item_id, item_name, price
FROM products
WHERE item_id = 'P012';

ROLLBACK;

-- Query 14. 특정 이벤트 상품 연결 기록 삭제 및 확인
-- 반복 실행을 위해 ROLLBACK으로 원본 복구
BEGIN TRANSACTION;

SELECT 'before' AS stage, COUNT(*) AS remaining_rows
FROM event_items
WHERE event_item_id = 3;

DELETE FROM event_items
WHERE event_item_id = 3;

SELECT 'after' AS stage, COUNT(*) AS remaining_rows
FROM event_items
WHERE event_item_id = 3;

ROLLBACK;


-- 6. 인덱스 (1개)

-- Query 15. 반복되는 이벤트명 검색을 빠르게 하기 위한 인덱스 생성
CREATE INDEX IF NOT EXISTS idx_events_event_name ON events(event_name);

-- SQLite3 전용: 인덱스 생성 및 사용 여부 확인
PRAGMA index_list(events);

EXPLAIN QUERY PLAN
SELECT * FROM events
WHERE event_name = 'purchase';