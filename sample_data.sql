-- 의류 이커머스 GA4 샘플 데이터
-- 모든 날짜와 시간은 한국 표준시(KST) 기준
-- SQLite3 전용 설정: 외래키 활성화

PRAGMA foreign_keys = ON;

BEGIN TRANSACTION;


-- 1. 사용자 정보 (12행)

INSERT INTO users (
    user_id, user_pseudo_id, first_seen_at, country
) VALUES
    (1, 'user_001', '2026-12-01 10:00:00', 'South Korea'),
    (2, 'user_002', '2026-12-02 11:00:00', 'South Korea'),
    (3, 'user_003', '2026-12-03 12:00:00', 'South Korea'),
    (4, 'user_004', '2026-12-04 13:00:00', 'South Korea'),
    (5, 'user_005', '2026-12-05 14:00:00', 'South Korea'),
    (6, 'user_006', '2026-12-06 15:00:00', 'South Korea'),
    (7, 'user_007', '2026-12-07 16:00:00', 'South Korea'),
    (8, 'user_008', '2026-12-08 17:00:00', 'South Korea'),
    (9, 'user_009', '2026-12-09 18:00:00', 'South Korea'),
    (10, 'user_010', '2026-12-10 19:00:00', 'South Korea'),
    (11, 'user_011', '2026-12-11 20:00:00', 'South Korea'),
    (12, 'user_012', '2026-12-12 21:00:00', 'South Korea');


-- 2. 세션 정보 (14행)

INSERT INTO sessions (
    session_id, user_id, ga_session_id,
    session_start_at, source, medium,
    campaign, device_category
) VALUES
    (1, 1, 1796086800, '2026-12-01 10:00:00', 'google', 'organic', NULL, 'mobile'),
    (2, 2, 1796176800, '2026-12-02 11:00:00', 'instagram', 'paid_social', 'winter_sale', 'mobile'),
    (3, 3, 1796266800, '2026-12-03 12:00:00', 'naver', 'cpc', 'winter_sale', 'desktop'),
    (4, 4, 1796356800, '2026-12-04 13:00:00', 'google', 'organic', NULL, 'desktop'),
    (5, 5, 1796446800, '2026-12-05 14:00:00', 'instagram', 'paid_social', 'new_arrivals', 'mobile'),
    (6, 6, 1796536800, '2026-12-06 15:00:00', 'naver', 'cpc', 'winter_sale', 'mobile'),
    (7, 7, 1796626800, '2026-12-07 16:00:00', '(direct)', '(none)', NULL, 'desktop'),
    (8, 8, 1796716800, '2026-12-08 17:00:00', 'kakao', 'referral', NULL, 'mobile'),
    (9, 9, 1796806800, '2026-12-09 18:00:00', 'naver', 'cpc', 'new_arrivals', 'mobile'),
    (10, 10, 1796896800, '2026-12-10 19:00:00', 'google', 'organic', NULL, 'desktop'),
    (11, 11, 1796986800, '2026-12-11 20:00:00', '(direct)', '(none)', NULL, 'mobile'),
    (12, 12, 1797076800, '2026-12-12 21:00:00', 'kakao', 'referral', NULL, 'tablet'),
    (13, 1, 1797123600, '2026-12-13 10:00:00', 'instagram', 'paid_social', 'winter_sale', 'mobile'),
    (14, 5, 1797224400, '2026-12-14 14:00:00', 'google', 'organic', NULL, 'mobile');

-- INSERT INTO events (session_id,event_name,event_timestamp) VALUES (999999,'page_view','2026-12-15 10:00:00');


-- 3. 이벤트 정보 (64행)

INSERT INTO events (
    event_id, session_id, event_name,
    event_timestamp, page_location, transaction_id
) VALUES
    (1, 1, 'session_start', '2026-12-01 10:00:00', 'https://shop.example/', NULL),
    (2, 1, 'page_view', '2026-12-01 10:01:00', 'https://shop.example/', NULL),
    (3, 1, 'view_item_list', '2026-12-01 10:02:00', 'https://shop.example/products', NULL),
    (4, 1, 'view_item', '2026-12-01 10:03:00', 'https://shop.example/products/P001', NULL),
    (5, 1, 'add_to_cart', '2026-12-01 10:04:00', 'https://shop.example/products/P001', NULL),
    (6, 1, 'view_item', '2026-12-01 10:05:00', 'https://shop.example/products/P002', NULL),
    (7, 1, 'add_to_cart', '2026-12-01 10:06:00', 'https://shop.example/products/P002', NULL),
    (8, 1, 'begin_checkout', '2026-12-01 10:07:00', 'https://shop.example/checkout', NULL),
    (9, 1, 'purchase', '2026-12-01 10:08:00', 'https://shop.example/order-complete', 'ORDER_001'),

    (10, 2, 'session_start', '2026-12-02 11:00:00', 'https://shop.example/', NULL),
    (11, 2, 'page_view', '2026-12-02 11:01:00', 'https://shop.example/', NULL),
    (12, 2, 'view_item', '2026-12-02 11:02:00', 'https://shop.example/products/P003', NULL),
    (13, 2, 'add_to_cart', '2026-12-02 11:03:00', 'https://shop.example/products/P003', NULL),
    (14, 2, 'remove_from_cart', '2026-12-02 11:04:00', 'https://shop.example/cart', NULL),

    (15, 3, 'session_start', '2026-12-03 12:00:00', 'https://shop.example/', NULL),
    (16, 3, 'page_view', '2026-12-03 12:01:00', 'https://shop.example/', NULL),
    (17, 3, 'view_item', '2026-12-03 12:02:00', 'https://shop.example/products/P004', NULL),
    (18, 3, 'add_to_cart', '2026-12-03 12:03:00', 'https://shop.example/products/P004', NULL),
    (19, 3, 'begin_checkout', '2026-12-03 12:04:00', 'https://shop.example/checkout', NULL),
    (20, 3, 'purchase', '2026-12-03 12:05:00', 'https://shop.example/order-complete', 'ORDER_002'),

    (21, 4, 'session_start', '2026-12-04 13:00:00', 'https://shop.example/', NULL),
    (22, 4, 'page_view', '2026-12-04 13:01:00', 'https://shop.example/', NULL),
    (23, 4, 'view_item', '2026-12-04 13:02:00', 'https://shop.example/products/P005', NULL),

    (24, 5, 'session_start', '2026-12-05 14:00:00', 'https://shop.example/', NULL),
    (25, 5, 'page_view', '2026-12-05 14:01:00', 'https://shop.example/', NULL),
    (26, 5, 'view_item', '2026-12-05 14:02:00', 'https://shop.example/products/P006', NULL),
    (27, 5, 'add_to_cart', '2026-12-05 14:03:00', 'https://shop.example/products/P006', NULL),

    (28, 6, 'session_start', '2026-12-06 15:00:00', 'https://shop.example/', NULL),
    (29, 6, 'page_view', '2026-12-06 15:01:00', 'https://shop.example/', NULL),
    (30, 6, 'view_item', '2026-12-06 15:02:00', 'https://shop.example/products/P007', NULL),
    (31, 6, 'add_to_cart', '2026-12-06 15:03:00', 'https://shop.example/products/P007', NULL),
    (32, 6, 'begin_checkout', '2026-12-06 15:04:00', 'https://shop.example/checkout', NULL),
    (33, 6, 'purchase', '2026-12-06 15:05:00', 'https://shop.example/order-complete', 'ORDER_003'),

    (34, 7, 'session_start', '2026-12-07 16:00:00', 'https://shop.example/', NULL),
    (35, 7, 'page_view', '2026-12-07 16:01:00', 'https://shop.example/', NULL),
    (36, 7, 'view_item', '2026-12-07 16:02:00', 'https://shop.example/products/P008', NULL),

    (37, 8, 'session_start', '2026-12-08 17:00:00', 'https://shop.example/', NULL),
    (38, 8, 'page_view', '2026-12-08 17:01:00', 'https://shop.example/', NULL),
    (39, 8, 'view_item', '2026-12-08 17:02:00', 'https://shop.example/products/P009', NULL),

    (40, 9, 'session_start', '2026-12-09 18:00:00', 'https://shop.example/', NULL),
    (41, 9, 'page_view', '2026-12-09 18:01:00', 'https://shop.example/', NULL),
    (42, 9, 'view_item', '2026-12-09 18:02:00', 'https://shop.example/products/P010', NULL),
    (43, 9, 'add_to_cart', '2026-12-09 18:03:00', 'https://shop.example/products/P010', NULL),

    (44, 10, 'session_start', '2026-12-10 19:00:00', 'https://shop.example/', NULL),
    (45, 10, 'page_view', '2026-12-10 19:01:00', 'https://shop.example/', NULL),
    (46, 10, 'view_item', '2026-12-10 19:02:00', 'https://shop.example/products/P002', NULL),
    (47, 10, 'add_to_cart', '2026-12-10 19:03:00', 'https://shop.example/products/P002', NULL),
    (48, 10, 'begin_checkout', '2026-12-10 19:04:00', 'https://shop.example/checkout', NULL),
    (49, 10, 'purchase', '2026-12-10 19:05:00', 'https://shop.example/order-complete', 'ORDER_004'),

    (50, 11, 'session_start', '2026-12-11 20:00:00', 'https://shop.example/', NULL),
    (51, 11, 'page_view', '2026-12-11 20:01:00', 'https://shop.example/', NULL),

    (52, 12, 'session_start', '2026-12-12 21:00:00', 'https://shop.example/', NULL),
    (53, 12, 'page_view', '2026-12-12 21:01:00', 'https://shop.example/', NULL),
    (54, 12, 'view_item', '2026-12-12 21:02:00', 'https://shop.example/products/P011', NULL),

    (55, 13, 'session_start', '2026-12-13 10:00:00', 'https://shop.example/', NULL),
    (56, 13, 'page_view', '2026-12-13 10:01:00', 'https://shop.example/', NULL),
    (57, 13, 'view_item', '2026-12-13 10:02:00', 'https://shop.example/products/P003', NULL),
    (58, 13, 'add_to_cart', '2026-12-13 10:03:00', 'https://shop.example/products/P003', NULL),
    (59, 13, 'begin_checkout', '2026-12-13 10:04:00', 'https://shop.example/checkout', NULL),
    (60, 13, 'purchase', '2026-12-13 10:05:00', 'https://shop.example/order-complete', 'ORDER_005'),

    (61, 14, 'session_start', '2026-12-14 14:00:00', 'https://shop.example/', NULL),
    (62, 14, 'page_view', '2026-12-14 14:01:00', 'https://shop.example/', NULL),
    (63, 14, 'view_item', '2026-12-14 14:02:00', 'https://shop.example/products/P006', NULL),
    (64, 14, 'add_to_cart', '2026-12-14 14:03:00', 'https://shop.example/products/P006', NULL);


-- 4. 상품 정보 (12행)

INSERT INTO products (
    product_id, item_id, item_name,
    item_category, item_brand, price
) VALUES
    (1, 'P001', '오버핏 반팔 티셔츠', 'TOP', 'Maison Thread', 29000),
    (2, 'P002', '와이드 데님 팬츠', 'BOTTOM', 'Maison Thread', 59000),
    (3, 'P003', '울 오버핏 코트', 'OUTER', 'Urban Stitch', 159000),
    (4, 'P004', '베이직 니트', 'TOP', 'Maison Thread', 49000),
    (5, 'P005', '코튼 셔츠', 'TOP', 'Studio Weave', 39000),
    (6, 'P006', '카고 팬츠', 'BOTTOM', 'Urban Stitch', 69000),
    (7, 'P007', '후드 집업', 'OUTER', 'Urban Stitch', 89000),
    (8, 'P008', '볼캡', 'ACC', 'Studio Weave', 25000),
    (9, 'P009', '머플러', 'ACC', 'Studio Weave', 35000),
    (10, 'P010', '스웨트셔츠', 'TOP', 'Maison Thread', 45000),
    (11, 'P011', '플리츠 스커트', 'BOTTOM', 'Studio Weave', 79000),
    (12, 'P012', '롱 패딩', 'OUTER', 'Urban Stitch', 199000);


-- 5. 이벤트별 상품 정보 (40행)

INSERT INTO event_items (
    event_item_id, event_id, product_id,
    quantity, item_price
) VALUES
    (1, 3, 1, 1, 29000),
    (2, 3, 2, 1, 59000),
    (3, 3, 3, 1, 159000),
    (4, 4, 1, 1, 29000),
    (5, 5, 1, 2, 29000),
    (6, 6, 2, 1, 59000),
    (7, 7, 2, 1, 59000),
    (8, 8, 1, 2, 29000),
    (9, 8, 2, 1, 59000),
    (10, 9, 1, 2, 29000),
    (11, 9, 2, 1, 59000),
    (12, 12, 3, 1, 159000),
    (13, 13, 3, 1, 159000),
    (14, 14, 3, 1, 159000),
    (15, 17, 4, 1, 49000),
    (16, 18, 4, 1, 49000),
    (17, 19, 4, 1, 49000),
    (18, 20, 4, 1, 49000),
    (19, 23, 5, 1, 39000),
    (20, 26, 6, 1, 69000),
    (21, 27, 6, 1, 69000),
    (22, 30, 7, 1, 89000),
    (23, 31, 7, 1, 89000),
    (24, 32, 7, 1, 89000),
    (25, 33, 7, 1, 89000),
    (26, 36, 8, 1, 25000),
    (27, 39, 9, 1, 35000),
    (28, 42, 10, 1, 45000),
    (29, 43, 10, 1, 45000),
    (30, 46, 2, 1, 59000),
    (31, 47, 2, 1, 59000),
    (32, 48, 2, 1, 59000),
    (33, 49, 2, 1, 59000),
    (34, 54, 11, 1, 79000),
    (35, 57, 3, 1, 159000),
    (36, 58, 3, 1, 159000),
    (37, 59, 3, 1, 159000),
    (38, 60, 3, 1, 159000),
    (39, 63, 6, 1, 69000),
    (40, 64, 6, 1, 69000);


COMMIT;