# 의류 이커머스 GA4 데이터베이스 설계 및 SQL 분석

> Codyssey 데이터베이스 미션 — 정보를 깔끔하게 정리하는 디지털 서랍장 만들기

SQLite3를 활용하여 의류 이커머스의 Google Analytics 4(GA4) 고객 행동 데이터를 관계형 데이터베이스로 구성하고, 데이터 모델링부터 데이터 입력, 조회, 조인, 집계, 수정·삭제, 인덱스까지 직접 구현한 프로젝트입니다.

본 프로젝트는 실제 쇼핑몰에서 수집한 데이터나 GA4 BigQuery Export의 원본 스키마를 사용하지 않습니다. GA4의 이벤트 기반 분석 방식을 참고하여 학습용 가상 데이터와 관계형 스키마를 직접 구성했으며, 데이터베이스 및 SQL의 핵심 개념을 이해하는 것을 목적으로 합니다.

---

## 목차

1. 프로젝트 개요 및 목표
2. 개발 환경 및 실행 파일
3. 데이터 모델링 및 ERD
4. 데이터 정의서
5. 제약조건과 데이터 무결성
6. GA4 가상 샘플 데이터
7. 데이터베이스 설치·생성·실행 방법
8. 핵심 SQL 쿼리 15개 및 실행 결과
9. 인덱스와 검색 성능 이해
10. 검증 및 실행 결과 저장 방법
11. 오류 해결 및 데이터베이스 초기화
12. 평가 항목별 설명
13. 최종 제출물 및 검수
14. 프로젝트 한계 및 개선 방향

---

## 1. 프로젝트 개요 및 목표

### 1.1 프로젝트 정보

| 항목 | 내용 |
| --- | --- |
| 프로젝트명 | 의류 이커머스 GA4 데이터베이스 설계 및 SQL 분석 |
| 도메인 | 온라인 의류 쇼핑몰의 고객 행동 분석 |
| 데이터베이스 | SQLite3 |
| 조작 및 실행 | macOS Terminal의 SQLite CLI |
| 구현 방식 | SQL 스크립트 실행 |
| 데이터 종류 | GA4 구조를 참고한 가상 샘플 데이터 |
| 테이블 수 | 5개 |
| 1:N 관계 수 | 4개 |
| 샘플 데이터 | 총 142행 |
| 핵심 SQL | 총 15개 |
| 분석 기간 | 2026-12-01 ~ 2026-12-14 (가상 데이터, KST) |

### 1.2 프로젝트 선정 이유

의류 쇼핑몰에서는 사용자의 방문, 상품 조회, 장바구니 추가, 결제 진행, 구매 완료 등 다양한 행동 데이터가 발생합니다. 이러한 정보를 한 개의 테이블이나 일반적인 스프레드시트에 모두 저장하면 같은 사용자 정보와 상품 정보가 여러 행에서 반복되어 데이터가 불필요하게 중복될 수 있습니다.

이에 따라 사용자, 방문 세션, 행동 이벤트, 상품, 이벤트에 포함된 상품 정보를 각각 구분하고, 테이블을 기본키와 외래키로 연결하는 관계형 데이터베이스를 설계했습니다.

특히 이커머스 데이터는 하나의 사용자에게 여러 세션이 발생하고, 하나의 세션에서 여러 이벤트가 발생하며, 하나의 구매 이벤트에 여러 상품이 포함될 수 있다는 특징이 있습니다. 이러한 관계를 모델링하는 과정에서 1:N 관계와 JOIN의 필요성을 직접 이해할 수 있습니다.

### 1.3 프로젝트의 핵심 목표

- 관계형 데이터베이스의 기본 구조와 테이블 분리 원칙 이해
- PK, FK, NOT NULL, UNIQUE, CHECK 제약조건을 통한 데이터 무결성 관리
- 부모 테이블과 자식 테이블을 올바른 순서로 생성하고 데이터 입력
- GA4의 사용자, 세션, 이벤트, 상품 데이터를 SQL로 연결
- WHERE, ORDER BY, LIMIT을 활용한 검색 및 정렬
- INNER JOIN과 LEFT JOIN을 통한 관계형 데이터 조회
- GROUP BY, COUNT, SUM, AVG를 활용한 마케팅 및 상품 지표 산출
- 서브쿼리를 이용한 구매 미발생 세션 추출
- UPDATE, DELETE 및 트랜잭션을 활용한 데이터 변경
- 인덱스 생성 및 실행 계획 확인
- 쿼리 실행 결과를 스크린샷 또는 텍스트로 증빙

### 1.4 도메인 흐름

다음은 쇼핑몰 내에서 일어날 수 있는 대표적인 사용자 행동 흐름입니다.

```mermaid
flowchart TD
    A["사용자 방문"] --> B["session_start"]
    B --> C["page_view"]
    C --> D["view_item_list"]
    C --> E["view_item"]
    D --> E
    E --> F["add_to_cart"]
    F --> G["begin_checkout"]
    G --> H["purchase"]
    F --> I["remove_from_cart"]
    E --> J["구매 없이 이탈"]
    I --> J
```

모든 사용자가 위 순서대로 행동하는 것은 아닙니다. 가상 데이터에는 상품 상세 조회까지만 진행한 세션, 장바구니에 상품을 담았지만 구매하지 않은 세션, 장바구니에서 상품을 삭제한 세션, 구매를 완료한 세션 등이 포함됩니다.

---

## 2. 개발 환경 및 실행 파일

### 2.1 기술 스택

| 구분 | 기술 | 사용 목적 |
| --- | --- | --- |
| DBMS | SQLite3 | 로컬 파일 기반 관계형 데이터베이스 생성 및 관리 |
| 언어 | SQL | 스키마 정의, 데이터 입력, 조회, 수정, 삭제 |
| 실행 도구 | Terminal / SQLite CLI | SQL 스크립트 실행 및 결과 확인 |
| 문서 | Markdown | 프로젝트 설명 및 실행 가이드 작성 |
| 모델링 | ERD | 테이블의 구조와 관계 표현 |

SQLite3는 별도 데이터베이스 서버를 실행할 필요 없이 하나의 데이터베이스 파일에 데이터를 저장합니다. 이 프로젝트에서는 백엔드 프레임워크, API, 웹 화면을 사용하지 않으며 View, Procedure, Trigger 등 과제에서 제외한 고급 기능도 사용하지 않습니다.

### 2.2 권장 프로젝트 구조

```text
ga4-fashion-db/
├── schema.sql                 # 필수: 테이블 및 제약조건 정의
├── sample_data.sql            # 필수: 가상 샘플 데이터 INSERT
├── queries.sql                # 필수: 핵심 SQL 15개
├── README.md                 # 프로젝트 설명서
├── ga4_fashion.db             # 실행을 통해 생성되는 SQLite DB 파일
│
├── results/                  # 필수: 쿼리별 실행 결과 증빙
│   ├── 00_schema.png         # 권장: 테이블 및 FK 확인
│   ├── 00_sample_data.png    # 권장: 테이블별 데이터 개수
│   ├── 01_purchase_events.png
│   ├── ...
│   ├── 15_index.png
│   └── all_queries.txt       # 이미지 대신 또는 함께 제출할 수 있는 텍스트 결과
│
└── docs/                     # 선택: 모델링 및 설명용 자료
    ├── GA4_데이터_정의서.png
    ├── GA4_users.png
    ├── GA4_sessions.png
    ├── GA4_events.png
    ├── GA4_products.png
    └── GA4_event_items.png
```

위 구조는 정리 및 제출을 위한 권장 예시입니다. 이미지와 데이터베이스 파일은 필요한 경우 해당 위치에 직접 복사해 배치하며, 실제 실행 결과 파일의 존재 여부는 제출 전에 확인해야 합니다.

### 2.3 각 SQL 파일의 역할

| 파일 | 포함 내용 | 실행 순서 |
| --- | --- | ---: |
| `schema.sql` | CREATE TABLE, 컬럼 타입, PK, FK, 기타 제약조건 | 1 |
| `sample_data.sql` | 사용자, 세션, 이벤트, 상품, 이벤트 상품 데이터의 INSERT | 2 |
| `queries.sql` | SELECT, JOIN, GROUP BY, 서브쿼리, UPDATE, DELETE, CREATE INDEX | 3 |

`schema.sql`과 `sample_data.sql`은 초기 데이터베이스에 한 번 실행합니다. `queries.sql`은 조회 쿼리와 검증용 트랜잭션을 포함하므로 반복 실습할 수 있습니다.

---

## 3. 데이터 모델링 및 ERD

### 3.1 데이터 모델링의 기본 원칙

- 사용자 정보는 사용자 단위로 저장
- 방문 정보는 세션 단위로 저장
- 행동 정보는 이벤트 단위로 저장
- 상품의 기본 정보는 상품 단위로 저장
- 이벤트와 상품 간 연결 정보는 이벤트 상품 단위로 저장
- 같은 사용자 또는 상품의 기본 정보를 반복해서 저장하지 않도록 설계
- 연결 관계는 FK를 사용해 부모 테이블의 PK를 참조

### 3.2 테이블 구성 및 역할

| 테이블 | 설명 | 1행의 의미 |
| --- | --- | --- |
| `users` | 사용자 식별 및 최초 방문 정보 | 고유 사용자 1명 |
| `sessions` | 사용자 방문과 유입 경로 정보 | 방문 세션 1건 |
| `events` | 세션 내 사용자의 행동 정보 | 행동 이벤트 1건 |
| `products` | 쇼핑몰 판매 상품 기본 정보 | 상품 1개 |
| `event_items` | 이벤트에 포함된 상품 및 수량·단가 정보 | 이벤트 내 상품 연결 기록 1건 |

### 3.3 ERD

```mermaid
erDiagram
    users ||--o{ sessions : "user_id"
    sessions ||--o{ events : "session_id"
    events ||--o{ event_items : "event_id"
    products ||--o{ event_items : "product_id"

    users {
        INTEGER user_id PK
        TEXT user_pseudo_id UK
        TEXT first_seen_at
        TEXT country
    }
    sessions {
        INTEGER session_id PK
        INTEGER user_id FK
        INTEGER ga_session_id
        TEXT session_start_at
        TEXT source
        TEXT medium
        TEXT campaign
        TEXT device_category
    }
    events {
        INTEGER event_id PK
        INTEGER session_id FK
        TEXT event_name
        TEXT event_timestamp
        TEXT page_location
        TEXT transaction_id UK
    }
    products {
        INTEGER product_id PK
        TEXT item_id UK
        TEXT item_name
        TEXT item_category
        TEXT item_brand
        INTEGER price
    }
    event_items {
        INTEGER event_item_id PK
        INTEGER event_id FK
        INTEGER product_id FK
        INTEGER quantity
        INTEGER item_price
    }
```

ERD의 `||`는 자식 행이 하나의 부모 행을 참조함을, `o{`는 하나의 부모 행에 연결되는 자식 행이 0개 이상일 수 있음을 의미합니다. 이 스키마에서는 네 외래키 모두 NOT NULL을 적용했습니다. `sessions`의 `(user_id, ga_session_id)` 복합 UNIQUE 제약조건과 컬럼별 NOT NULL·CHECK 조건은 다음 데이터 정의서 및 제약조건 설명에 별도로 명시합니다.

### 3.4 테이블 간 관계

| 부모 테이블 | 자식 테이블 | 관계 | 참조 컬럼 |
| --- | --- | --- | --- |
| users | sessions | 1:N | sessions.user_id → users.user_id |
| sessions | events | 1:N | events.session_id → sessions.session_id |
| events | event_items | 1:N | event_items.event_id → events.event_id |
| products | event_items | 1:N | event_items.product_id → products.product_id |

#### 사용자와 방문 세션의 관계

한 사용자가 쇼핑몰에 여러 번 방문할 수 있으므로 사용자 정보와 방문 정보는 별도의 테이블로 관리합니다.

예를 들어 가상 데이터에서 사용자 1번은 세션 1번과 세션 13번을 가지고 있습니다.

| users.user_id | user_pseudo_id |
| ---: | --- |
| 1 | user_001 |

| sessions.session_id | sessions.user_id | source |
| ---: | ---: | --- |
| 1 | 1 | google |
| 13 | 1 | instagram |

사용자 ID 1은 `users` 테이블에서 한 번만 저장되지만, `sessions` 테이블의 FK에서는 여러 번 등장할 수 있습니다.

#### 세션과 행동 이벤트의 관계

사용자는 한 번의 방문에서 여러 페이지를 조회하고 상품을 선택하며 장바구니 또는 결제 기능을 이용할 수 있습니다. 따라서 세션 ID를 기준으로 해당 세션 안에서 발생한 여러 이벤트를 연결합니다.

#### 이벤트와 상품의 관계

하나의 상품 조회·장바구니·구매 이벤트에 여러 상품이 포함될 수 있습니다. 반대로 특정 상품은 여러 이벤트에 반복해서 포함될 수 있습니다.

이벤트와 상품의 다대다(N:M) 관계를 직접 하나의 FK로 표현하지 않고, 중간 테이블인 `event_items`를 사용하여 두 개의 1:N 관계로 분리했습니다.

```mermaid
flowchart LR
    E["events<br/>1개 이벤트"] -->|"1:N"| I["event_items<br/>상품 연결 기록"]
    P["products<br/>1개 상품"] -->|"1:N"| I
```

예를 들어 이벤트 9번(ORDER_001)은 두 종류의 상품과 연결됩니다.

| event_item_id | event_id | product_id | quantity | item_price |
| ---: | ---: | ---: | ---: | ---: |
| 10 | 9 | 1 | 2 | 29000 |
| 11 | 9 | 2 | 1 | 59000 |

상품 1번의 수량은 2개이며 상품 2번의 수량은 1개입니다. 이 주문의 상품 매출은 29000 × 2 + 59000 × 1 = 117000원입니다.

### 3.5 왜 한 개의 테이블로 저장하지 않았는가?

사용자, 세션, 이벤트, 상품을 한 개의 테이블로 합쳐 저장하는 경우 하나의 사용자와 상품이 여러 이벤트에 포함될 때마다 사용자 식별자, 상품명, 상품 카테고리 등 동일한 정보가 반복됩니다.

별도의 테이블로 분리하면 다음과 같은 장점이 있습니다.

- 사용자 또는 상품의 기본 정보 중복을 줄일 수 있습니다.
- 특정 정보가 수정되었을 때 여러 이벤트 행을 반복 수정할 필요가 줄어듭니다.
- FK 제약조건을 통해 존재하지 않는 사용자, 세션, 상품을 참조하는 오류를 방지할 수 있습니다.
- 필요한 테이블만 JOIN하여 요구사항에 맞는 데이터를 조회할 수 있습니다.

다만 `products.price`와 `event_items.item_price`는 의미가 다릅니다. 상품의 현재 가격과 이벤트 발생 당시 가격을 구분하여, 현재 가격이 변경되더라도 과거 구매 금액을 분석할 수 있도록 설계했습니다.

---

## 4. 데이터 정의서

### 4.1 표기 규칙

| 표기 | 의미 |
| --- | --- |
| PK | PRIMARY KEY: 각 행의 고유 식별자 |
| FK | FOREIGN KEY: 다른 테이블의 키 참조 |
| NN | NOT NULL: NULL 입력 금지 |
| UQ | UNIQUE: 값 또는 컬럼 조합의 중복 방지 |
| CHECK | 지정한 조건을 충족하는 값만 허용 |
| - | 해당 컬럼에 별도로 정의한 제약조건 없음 |

PK는 후보키 중 선택된 대표 식별자입니다. UQ는 UNIQUE 제약조건을 의미하며, NULL이 허용되는 UNIQUE 컬럼은 반드시 후보키라고 볼 수 없습니다. 예를 들어 `users.user_pseudo_id`는 NOT NULL과 UNIQUE가 함께 적용되어 후보키가 될 수 있지만, `events.transaction_id`는 구매가 아닌 이벤트에서 NULL을 허용합니다.

### 4.2 users – 사용자 정보

| 컬럼명 | 타입 | 제약조건 | 설명 |
| --- | --- | --- | --- |
| user_id | INTEGER | PK | 내부 사용자 고유 식별자 |
| user_pseudo_id | TEXT | NN, UQ | GA4 형태의 가명 사용자 식별자 |
| first_seen_at | TEXT | NN | 최초 방문 일시 |
| country | TEXT | - | 접속 국가 |

**설계 목적:** 한 사용자의 기본 정보를 한 곳에 저장하고, 방문 세션을 해당 사용자와 연결합니다.

### 4.3 sessions – 방문 세션 정보

| 컬럼명 | 타입 | 제약조건 | 설명 |
| --- | --- | --- | --- |
| session_id | INTEGER | PK | 내부 방문 세션 고유 식별자 |
| user_id | INTEGER | FK, NN | users.user_id 참조 |
| ga_session_id | INTEGER | NN | GA4 형태의 세션 식별자 |
| session_start_at | TEXT | NN | 세션 시작 일시 |
| source | TEXT | NN | 유입 출처 |
| medium | TEXT | NN | 유입 매체 |
| campaign | TEXT | - | 캠페인명 |
| device_category | TEXT | NN | 접속 기기 유형 |

추가 제약조건: `UNIQUE (user_id, ga_session_id)`

**설계 목적:** 사용자별 여러 방문을 관리하고 유입 경로와 기기를 분석합니다. GA 형태의 세션 ID뿐 아니라 내부 PK도 두어 다른 테이블에서 참조할 수 있도록 했습니다.

### 4.4 events – 행동 이벤트 정보

| 컬럼명 | 타입 | 제약조건 | 설명 |
| --- | --- | --- | --- |
| event_id | INTEGER | PK | 행동 이벤트 고유 식별자 |
| session_id | INTEGER | FK, NN | sessions.session_id 참조 |
| event_name | TEXT | NN | GA4 형태의 이벤트명 |
| event_timestamp | TEXT | NN | 이벤트 발생 일시 |
| page_location | TEXT | - | 이벤트가 발생한 페이지 URL |
| transaction_id | TEXT | UQ | 구매 거래 식별자, 구매가 아닌 이벤트에서는 NULL |

**설계 목적:** 사용자가 세션 내에서 발생시킨 행동을 기록하여 조회·구매 등의 이벤트 분석을 수행합니다.

`transaction_id`에는 UNIQUE 제약조건을 적용하여 입력된 동일한 주문 번호가 중복 저장되지 않도록 했습니다. SQLite의 UNIQUE 제약조건은 여러 NULL 값을 허용하므로 비구매 이벤트에 NULL을 사용할 수 있습니다. 현재 스키마가 반드시 모든 purchase 이벤트의 transaction_id를 채우도록 강제하는 것은 아니며, 가상 데이터 입력 시 그 규칙을 따릅니다.

### 4.5 products – 의류 상품 정보

| 컬럼명 | 타입 | 제약조건 | 설명 |
| --- | --- | --- | --- |
| product_id | INTEGER | PK | 내부 상품 고유 식별자 |
| item_id | TEXT | NN, UQ | GA4 형태의 고유 상품 코드 |
| item_name | TEXT | NN | 상품명 |
| item_category | TEXT | NN | 상품 카테고리 |
| item_brand | TEXT | NN | 브랜드명 |
| price | INTEGER | NN, CHECK(price >= 0) | 현재 상품 단가(원) |

**설계 목적:** 상품 기본 정보를 별도로 저장하여 동일한 상품이 여러 이벤트에 포함되는 경우에도 상품명과 카테고리의 기본 정보를 반복 저장하지 않습니다.

### 4.6 event_items – 이벤트별 상품 연결 정보

| 컬럼명 | 타입 | 제약조건 | 설명 |
| --- | --- | --- | --- |
| event_item_id | INTEGER | PK | 이벤트 상품 연결 기록 식별자 |
| event_id | INTEGER | FK, NN | events.event_id 참조 |
| product_id | INTEGER | FK, NN | products.product_id 참조 |
| quantity | INTEGER | NN, CHECK(quantity > 0) | 해당 이벤트에서의 상품 수량 |
| item_price | INTEGER | NN, CHECK(item_price >= 0) | 이벤트 발생 당시 상품 단가(원) |

**설계 목적:** 이벤트와 상품을 연결하고 당시 수량과 단가를 저장합니다. 상품 현재 가격과 별도로 발생 당시 가격을 저장하기 때문에 구매 당시 금액을 계산할 수 있습니다.

### 4.7 데이터 타입 선정 기준

| 저장 타입 | 적용 사례 | 선정 이유 |
| --- | --- | --- |
| INTEGER | PK, FK, ga_session_id | 숫자형 식별자 저장 |
| INTEGER | quantity, price, item_price | 수량과 원화 정수 금액 계산 |
| TEXT | item_name, event_name, source, medium | 문자열 저장 및 조건 검색 |
| TEXT | item_id, user_pseudo_id, transaction_id | 숫자·문자가 섞인 고유 코드 저장 |
| TEXT | first_seen_at, session_start_at, event_timestamp | 통일된 날짜 및 시간 형식 저장 |

SQLite에는 독립적인 DATE/DATETIME 저장 클래스가 없으므로 가상 데이터의 날짜와 시간은 `YYYY-MM-DD HH:MM:SS` 형태의 TEXT로 저장합니다. 동일한 형식과 시간대 기준으로 기록하면 문자열 정렬을 통해 시간 순서를 확인할 수 있습니다. 이 프로젝트의 시각 문자열은 KST 기준이며, 별도의 UTC 오프셋 컬럼을 사용하지 않았습니다.

SQLite의 일반 테이블에서 타입 선언은 타입 친화도(type affinity)를 의미하므로 선언된 타입만으로 모든 입력 형식이 엄격히 강제되는 것은 아닙니다. 본 과제는 기본적인 제약조건과 올바른 샘플 데이터 입력에 초점을 맞췄으며, 엄격한 타입 검증은 향후 확장 항목입니다.

---

## 5. 제약조건과 데이터 무결성

### 5.1 PRIMARY KEY

각 테이블의 행을 고유하게 식별하기 위해 PK를 정의했습니다.

| 테이블 | PRIMARY KEY |
| --- | --- |
| users | user_id |
| sessions | session_id |
| events | event_id |
| products | product_id |
| event_items | event_item_id |

SQLite에서 `INTEGER PRIMARY KEY`는 일반적인 rowid 테이블의 내부 행 식별자와 연결됩니다. 샘플 데이터에서는 관계를 직접 이해하기 쉽도록 ID를 명시적으로 입력했습니다. AUTOINCREMENT는 따로 사용하지 않았습니다.

### 5.2 FOREIGN KEY

외래키는 자식 테이블이 부모 테이블의 키를 참조하도록 제한합니다.

```sql
FOREIGN KEY (user_id)
    REFERENCES users(user_id)
```

예를 들어 users에 없는 user_id를 sessions에 입력하려 하면 외래키 제약조건에 의해 거부됩니다.

SQLite에서는 연결마다 외래키 기능을 활성화할 필요가 있으므로, 스크립트의 시작 부분과 검증용 SQLite 세션에서 다음 명령을 실행합니다.

```sql
PRAGMA foreign_keys = ON;
PRAGMA foreign_keys;
```

정상적으로 활성화된 경우 1이 출력됩니다.

### 5.3 NOT NULL과 UNIQUE

```sql
user_pseudo_id TEXT NOT NULL UNIQUE
```

- NOT NULL: 사용자의 식별자가 NULL이 되는 것을 방지합니다.
- UNIQUE: 동일한 사용자 식별자가 두 번 입력되는 것을 방지합니다.

```sql
UNIQUE (user_id, ga_session_id)
```

복합 UNIQUE는 컬럼 하나의 값이 아니라 두 컬럼의 조합 중복을 제한합니다.

### 5.4 CHECK

```sql
quantity INTEGER NOT NULL CHECK (quantity > 0),
item_price INTEGER NOT NULL CHECK (item_price >= 0)
```

정상적인 수량과 금액을 저장하도록 양수 수량, 0 이상의 단가 조건을 적용했습니다.

### 5.5 트랜잭션 (Transaction)

트랜잭션은 관련 데이터 처리 작업들을 하나의 단위로 묶는 방법입니다.

```sql
BEGIN TRANSACTION;

-- 여러 SQL 작업 수행

COMMIT;
```

- BEGIN TRANSACTION: 트랜잭션 시작
- COMMIT: 트랜잭션의 변경 내용을 확정하여 저장
- ROLLBACK: 해당 트랜잭션의 변경 내용을 취소

스키마 생성과 샘플 데이터 입력에는 COMMIT으로 작업을 확정합니다.

핵심 쿼리 중 UPDATE와 DELETE는 실습을 위해 변경 전후의 조회 결과를 출력한 뒤 ROLLBACK합니다. 이렇게 하면 변경 자체가 실제로 이루어지는 것을 확인하면서도 원본 샘플 데이터를 보존하고 같은 쿼리를 다시 실행할 수 있습니다. 인덱스는 별도 트랜잭션으로 복구하지 않으므로 생성 후 데이터베이스에 유지됩니다.

---

## 6. GA4 가상 샘플 데이터

### 6.1 테이블별 데이터 구성

| 테이블 | 데이터 개수 | 주요 특징 |
| --- | ---: | --- |
| users | 12 | 가명 사용자 12명 |
| sessions | 14 | 사용자 1번, 5번의 재방문 포함 |
| events | 64 | 세션 시작, 조회, 장바구니, 구매 행동 포함 |
| products | 12 | 상의, 하의, 아우터, 액세서리 |
| event_items | 40 | 이벤트와 상품 간 연결 기록 |
| **총합** | **142** | 모든 테이블에 최소 10행 이상 |

### 6.2 이벤트 정의

| 이벤트명 | 의미 | 이벤트 개수 |
| --- | --- | ---: |
| session_start | 방문 세션 시작 | 14 |
| page_view | 페이지 조회 | 14 |
| view_item_list | 상품 목록 조회 | 1 |
| view_item | 상품 상세 조회 | 14 |
| add_to_cart | 장바구니 추가 | 10 |
| remove_from_cart | 장바구니 상품 제거 | 1 |
| begin_checkout | 결제 진행 시작 | 5 |
| purchase | 구매 완료 | 5 |
| 합계 | | 64 |

### 6.3 유입 경로 및 기기 데이터

| source | medium | 설명 | 세션 수 |
| --- | --- | --- | ---: |
| google | organic | Google 자연 검색 | 4 |
| instagram | paid_social | Instagram 광고 유입 예시 | 3 |
| naver | cpc | Naver 클릭당 과금 광고 예시 | 3 |
| (direct) | (none) | 직접 유입 | 2 |
| kakao | referral | Kakao 추천 유입 예시 | 2 |

`device_category`에는 mobile, desktop, tablet 세 가지 유형을 사용했습니다.

- mobile: 9세션
- desktop: 4세션
- tablet: 1세션

### 6.4 상품 카테고리 및 상품 가격

| 카테고리 | 의미 |
| --- | --- |
| TOP | 상의 |
| BOTTOM | 하의 |
| OUTER | 아우터 |
| ACC | 액세서리 |

상품 코드 예시로 P001(오버핏 반팔 티셔츠), P002(와이드 데님 팬츠), P003(울 오버핏 코트), P012(롱 패딩) 등이 존재합니다.

### 6.5 샘플 데이터 입력 순서

```mermaid
flowchart TD
    A["1. users INSERT"] --> B["2. sessions INSERT"]
    B --> C["3. events INSERT"]
    C --> D["4. products INSERT"]
    C --> E["5. event_items INSERT"]
    D --> E
```

외래키 제약조건을 만족하려면 부모 데이터가 입력된 이후 자식 테이블의 데이터가 입력되어야 합니다. products는 events와 직접적인 FK 관계는 없으므로 event_items에 데이터를 입력하기 전에 입력되면 됩니다.

### 6.6 주요 분석 기준

가상 샘플 데이터로 확인할 수 있는 핵심 수치는 다음과 같습니다.

| 지표 | 값 | 계산 기준 |
| --- | ---: | --- |
| 전체 사용자 | 12명 | users 행 개수 |
| 전체 세션 | 14건 | sessions 행 개수 |
| 전체 이벤트 | 64건 | events 행 개수 |
| 구매 이벤트 | 5건 | event_name = purchase |
| 구매 세션 | 5건 | purchase 이벤트가 발생한 세션 고유 개수 |
| 비구매 세션 | 9건 | 구매 이벤트가 없는 세션 수 |
| 판매 수량 | 7개 | purchase 이벤트에 연결된 quantity 합계 |
| 전체 상품 매출 | 473000원 | purchase 이벤트의 quantity × item_price 합계 |

여기서 구매 이벤트 수는 구매를 발생시킨 사용자 수와 동일한 지표가 아닙니다. 또한 세션은 사용자보다 많을 수 있으며, 한 주문에 여러 상품이 포함되므로 주문 수와 이벤트 상품 행 수 역시 다를 수 있습니다.

위 수치는 실제 쇼핑몰 실적이 아니라 원본 가상 샘플 데이터에 대한 검증 기준입니다.

---

## 7. 데이터베이스 설치·생성·실행 방법

### 7.1 SQLite3 설치 확인

macOS 터미널을 열고 다음 명령으로 SQLite3 사용 가능 여부를 확인합니다.

```bash
sqlite3 --version
```

버전 정보가 출력되면 별도의 서버 설치 없이 사용할 수 있습니다. 명령어를 찾을 수 없는 경우 SQLite3가 설치되어 있거나 PATH가 올바르게 설정되어 있는지 확인합니다.

### 7.2 프로젝트 폴더 준비

실제 SQL 파일이 들어 있는 프로젝트 폴더로 이동합니다.

```bash
cd ga4-fashion-db
ls -l
mkdir -p results
```

다음 세 파일이 위치하는지 확인합니다.

```text
schema.sql
sample_data.sql
queries.sql
```

이미 프로젝트 폴더 안에 있다면 cd 명령어는 다시 실행하지 않습니다.

### 7.3 방법 A – 터미널에서 SQL 파일 순차 실행

초기 데이터베이스에 다음 명령을 순서대로 실행합니다.

```bash
# 1. 테이블과 제약조건 생성
sqlite3 -bail ga4_fashion.db < schema.sql

# 2. 샘플 데이터 입력
sqlite3 -bail ga4_fashion.db < sample_data.sql

# 3. 핵심 SQL 쿼리 실행
sqlite3 -bail -header -column ga4_fashion.db < queries.sql
```

`-bail` 옵션은 SQL 오류가 발생했을 때 실행을 중단하도록 설정합니다. `ga4_fashion.db`가 없으면 SQLite가 데이터베이스를 생성합니다.

**주의:** 이미 테이블 및 샘플 데이터가 존재하는 경우 처음 두 명령을 그대로 다시 실행하지 않습니다. CREATE TABLE 또는 PRIMARY KEY / UNIQUE 중복 오류가 발생할 수 있습니다.

### 7.4 방법 B – SQLite CLI에서 .read 명령어 실행

일반 터미널에서 데이터베이스에 접속합니다.

```bash
sqlite3 ga4_fashion.db
```

정상적으로 실행하면 sqlite> 프롬프트가 표시됩니다.

```sql
.headers on
.mode column
PRAGMA foreign_keys = ON;
```

초기 상태에서 다음 명령으로 SQL 파일을 읽습니다.

```sql
.read schema.sql
.read sample_data.sql
```

테이블과 데이터 입력이 완료된 후 핵심 쿼리를 실행합니다.

```sql
.echo on
.read queries.sql
```

| 명령어 | 역할 |
| --- | --- |
| .headers on | 조회 결과에 컬럼명 출력 |
| .mode column | 조회 결과의 열 정렬 |
| .echo on | 파일에서 실행되는 SQL 문장도 함께 표시 |
| .read | SQL 파일 읽기 및 실행 |
| .tables | 생성된 테이블 목록 확인 |
| .schema | 생성된 테이블과 인덱스의 SQL 정의 확인 |
| .databases | 연결된 데이터베이스 경로 확인 |
| .quit | SQLite CLI 종료 |

점(.)으로 시작하는 명령은 SQLite CLI의 전용 명령이고 일반 SQL 문법이 아닙니다. CLI 명령에는 세미콜론을 붙이지 않으며, 일반 SQL 문에는 세미콜론을 붙입니다.

### 7.5 데이터베이스 상태 확인

```sql
.tables
.schema
PRAGMA foreign_keys;
```

예상 테이블 목록:

```text
event_items  events  products  sessions  users
```

SQLite는 파일 기반이므로 `.quit` 후 다시 접속해도 이미 저장한 테이블과 데이터가 유지됩니다. 처음부터 새로 실행하려면 11장의 초기화 방법을 참고합니다.

---

## 8. 핵심 SQL 쿼리 15개 및 실행 결과

### 8.1 쿼리 구성

| 분류 | 요구 개수 | 작성 개수 | Query 번호 |
| --- | ---: | ---: | --- |
| 기본 조회 | 4 | 4 | 01~04 |
| 조인 | 4 | 4 | 05~08 |
| 집계 | 3 | 3 | 09~11 |
| 서브쿼리 | 1 | 1 | 12 |
| 수정 및 삭제 | 2 | 2 | 13~14 |
| 인덱스 | 1 | 1 | 15 |
| **합계** | **15** | **15** | |

아래의 SQL은 현재 간소화된 `queries.sql`과 일치합니다. Query 13~15에는 실행 결과 검증을 위한 추가 SELECT 또는 SQLite 전용 확인 명령이 포함되어 있지만, 핵심 요구사항 단위로는 각각 하나의 쿼리 과제를 구성합니다.

실행 결과는 앞서 정의한 142행의 원본 가상 데이터를 SQLite 엔진에서 재현하여 얻은 검증 기준입니다. 본인의 터미널에서 실행한 결과 캡처나 텍스트 파일은 별도로 `results/`에 보관해야 합니다.

### Query 01. 구매 이벤트 조회

**분류:** 기본 조회

**분석 목적:** 구매 완료 이벤트와 거래 번호, 발생 일시를 확인합니다.

**SQL 코드**

```sql
SELECT event_id, session_id, event_name, transaction_id, event_timestamp
FROM events
WHERE event_name = 'purchase'
ORDER BY event_timestamp ASC;
```

**작동 원리**

event_name이 purchase인 행만 WHERE로 선별하고 발생 일시를 오름차순으로 정렬합니다.

**실행 결과 (가상 데이터 기준)**

조회 결과: **5행**

| event_id | session_id | event_name | transaction_id | event_timestamp |
| --- | --- | --- | --- | --- |
| 9 | 1 | purchase | ORDER_001 | 2026-12-01 10:08:00 |
| 20 | 3 | purchase | ORDER_002 | 2026-12-03 12:05:00 |
| 33 | 6 | purchase | ORDER_003 | 2026-12-06 15:05:00 |
| 49 | 10 | purchase | ORDER_004 | 2026-12-10 19:05:00 |
| 60 | 13 | purchase | ORDER_005 | 2026-12-13 10:05:00 |

**결과 해석**

샘플 데이터에서 구매 이벤트는 총 5건입니다. transaction_id는 개별 구매 거래를 식별합니다.

**권장 증빙 파일명:** `results/01_purchase_events.png`

---

### Query 02. 모바일 방문 세션 조회

**분류:** 기본 조회

**분석 목적:** 모바일 기기로 유입된 세션의 사용자와 유입 출처·매체를 확인합니다.

**SQL 코드**

```sql
SELECT session_id, user_id, source, medium, device_category
FROM sessions
WHERE device_category = 'mobile'
ORDER BY session_id ASC;
```

**작동 원리**

device_category가 mobile인 행을 WHERE로 선별한 뒤 session_id 순으로 정렬합니다.

**실행 결과 (가상 데이터 기준)**

조회 결과: **9행**

| session_id | user_id | source | medium | device_category |
| --- | --- | --- | --- | --- |
| 1 | 1 | google | organic | mobile |
| 2 | 2 | instagram | paid_social | mobile |
| 5 | 5 | instagram | paid_social | mobile |
| 6 | 6 | naver | cpc | mobile |
| 8 | 8 | kakao | referral | mobile |
| 9 | 9 | naver | cpc | mobile |
| 11 | 11 | (direct) | (none) | mobile |
| 13 | 1 | instagram | paid_social | mobile |
| 14 | 5 | google | organic | mobile |

**결과 해석**

전체 14세션 가운데 모바일 세션은 9건입니다. 사용자 수가 아니라 세션 행 수임에 주의합니다.

**권장 증빙 파일명:** `results/02_mobile_sessions.png`

---

### Query 03. 상의 카테고리 상품 조회

**분류:** 기본 조회

**분석 목적:** 상의(TOP)에 속한 상품 정보를 가격이 낮은 순서대로 확인합니다.

**SQL 코드**

```sql
SELECT item_id, item_name, item_category, price
FROM products
WHERE item_category = 'TOP'
ORDER BY price ASC;
```

**작동 원리**

item_category가 TOP인 상품만 필터링하고 price ASC로 오름차순 정렬합니다.

**실행 결과 (가상 데이터 기준)**

조회 결과: **4행**

| item_id | item_name | item_category | price |
| --- | --- | --- | --- |
| P001 | 오버핏 반팔 티셔츠 | TOP | 29000 |
| P005 | 코튼 셔츠 | TOP | 39000 |
| P010 | 스웨트셔츠 | TOP | 45000 |
| P004 | 베이직 니트 | TOP | 49000 |

**결과 해석**

TOP 상품은 4종이며 가장 낮은 가격은 오버핏 반팔 티셔츠의 29000원입니다.

**권장 증빙 파일명:** `results/03_category_products.png`

---

### Query 04. 가격이 높은 상품 5개 조회

**분류:** 기본 조회

**분석 목적:** 전체 상품 중 현재 가격이 높은 상위 5개 상품을 확인합니다.

**SQL 코드**

```sql
SELECT item_id, item_name, item_category, price
FROM products
ORDER BY price DESC
LIMIT 5;
```

**작동 원리**

ORDER BY price DESC로 높은 가격부터 정렬하고 LIMIT 5로 출력 행을 다섯 개로 제한합니다.

**실행 결과 (가상 데이터 기준)**

조회 결과: **5행**

| item_id | item_name | item_category | price |
| --- | --- | --- | --- |
| P012 | 롱 패딩 | OUTER | 199000 |
| P003 | 울 오버핏 코트 | OUTER | 159000 |
| P007 | 후드 집업 | OUTER | 89000 |
| P011 | 플리츠 스커트 | BOTTOM | 79000 |
| P006 | 카고 팬츠 | BOTTOM | 69000 |

**결과 해석**

가장 높은 가격의 상품은 롱 패딩(199000원)입니다. 판매량이나 매출 순위가 아니라 상품 현재 가격 순위입니다.

**권장 증빙 파일명:** `results/04_price_top5.png`

---

### Query 05. 사용자별 방문 세션 조회

**분류:** INNER JOIN

**분석 목적:** 사용자가 어떤 세션을 통해 쇼핑몰에 방문했는지 확인합니다.

**SQL 코드**

```sql
SELECT u.user_id, u.user_pseudo_id, s.session_id, s.source, s.medium
FROM users AS u
INNER JOIN sessions AS s ON u.user_id = s.user_id
ORDER BY u.user_id, s.session_id;
```

**작동 원리**

users의 PK인 user_id와 sessions의 FK인 user_id가 일치하는 행을 INNER JOIN으로 연결합니다. u와 s는 테이블 별칭입니다.

**실행 결과 (가상 데이터 기준)**

조회 결과: **14행**

| user_id | user_pseudo_id | session_id | source | medium |
| --- | --- | --- | --- | --- |
| 1 | user_001 | 1 | google | organic |
| 1 | user_001 | 13 | instagram | paid_social |
| 2 | user_002 | 2 | instagram | paid_social |
| 3 | user_003 | 3 | naver | cpc |
| 4 | user_004 | 4 | google | organic |
| 5 | user_005 | 5 | instagram | paid_social |
| 5 | user_005 | 14 | google | organic |
| 6 | user_006 | 6 | naver | cpc |
| 7 | user_007 | 7 | (direct) | (none) |
| 8 | user_008 | 8 | kakao | referral |
| 9 | user_009 | 9 | naver | cpc |
| 10 | user_010 | 10 | google | organic |
| 11 | user_011 | 11 | (direct) | (none) |
| 12 | user_012 | 12 | kakao | referral |

**결과 해석**

14개의 세션 행이 조회됩니다. 사용자 1번은 session_id 1과 13, 사용자 5번은 session_id 5와 14로 연결되므로 1:N 관계를 확인할 수 있습니다.

**권장 증빙 파일명:** `results/05_user_sessions.png`

---

### Query 06. 상품 상세 조회 이벤트의 상품 정보 확인

**분류:** INNER JOIN

**분석 목적:** 상품 상세 조회 이벤트가 어떤 상품과 연결되었으며 당시 단가는 얼마였는지 확인합니다.

**SQL 코드**

```sql
SELECT e.event_id, e.session_id, ei.product_id, ei.item_price
FROM events AS e
INNER JOIN event_items AS ei ON e.event_id = ei.event_id
WHERE e.event_name = 'view_item'
ORDER BY e.event_id;
```

**작동 원리**

events와 event_items를 event_id로 INNER JOIN하고 view_item 이벤트만 조회합니다. 간소화된 쿼리는 상품명 대신 product_id를 사용합니다.

**실행 결과 (가상 데이터 기준)**

조회 결과: **14행**

| event_id | session_id | product_id | item_price |
| --- | --- | --- | --- |
| 4 | 1 | 1 | 29000 |
| 6 | 1 | 2 | 59000 |
| 12 | 2 | 3 | 159000 |
| 17 | 3 | 4 | 49000 |
| 23 | 4 | 5 | 39000 |
| 26 | 5 | 6 | 69000 |
| 30 | 6 | 7 | 89000 |
| 36 | 7 | 8 | 25000 |
| 39 | 8 | 9 | 35000 |
| 42 | 9 | 10 | 45000 |
| 46 | 10 | 2 | 59000 |
| 54 | 12 | 11 | 79000 |
| 57 | 13 | 3 | 159000 |
| 63 | 14 | 6 | 69000 |

**결과 해석**

상품 상세 조회 이벤트에 연결된 상품 정보 14행이 반환됩니다. 같은 상품이 여러 세션에서 반복 조회될 수 있습니다.

**권장 증빙 파일명:** `results/06_product_view_events.png`

---

### Query 07. 구매 이벤트별 유입 경로 조회

**분류:** INNER JOIN

**분석 목적:** 구매 거래가 발생한 세션의 유입 출처와 매체를 확인합니다.

**SQL 코드**

```sql
SELECT e.transaction_id, s.source, s.medium
FROM events AS e
INNER JOIN sessions AS s ON e.session_id = s.session_id
WHERE e.event_name = 'purchase'
ORDER BY e.transaction_id;
```

**작동 원리**

events와 sessions를 session_id로 INNER JOIN하고 purchase 이벤트만 선별합니다.

**실행 결과 (가상 데이터 기준)**

조회 결과: **5행**

| transaction_id | source | medium |
| --- | --- | --- |
| ORDER_001 | google | organic |
| ORDER_002 | naver | cpc |
| ORDER_003 | naver | cpc |
| ORDER_004 | google | organic |
| ORDER_005 | instagram | paid_social |

**결과 해석**

거래 번호 5개와 연결된 세션의 source, medium이 반환됩니다. 이 값은 본 실습의 세션 유입 경로이며 실제 GA4의 고급 기여 분석 모델을 구현한 것은 아닙니다.

**권장 증빙 파일명:** `results/07_purchase_source.png`

---

### Query 08. 상품 이벤트 기록이 없는 상품 조회

**분류:** LEFT JOIN

**분석 목적:** 어떤 상품이 event_items에 연결된 기록을 전혀 갖지 않는지 확인합니다.

**SQL 코드**

```sql
SELECT p.item_id, p.item_name, p.item_category
FROM products AS p
LEFT JOIN event_items AS ei ON p.product_id = ei.product_id
WHERE ei.event_item_id IS NULL
ORDER BY p.product_id;
```

**작동 원리**

products를 왼쪽 테이블로 두고 product_id 기준으로 event_items와 LEFT JOIN합니다. 일치하는 연결 기록이 없으면 오른쪽 컬럼은 NULL이 되므로 ei.event_item_id IS NULL 조건으로 선택합니다.

**실행 결과 (가상 데이터 기준)**

조회 결과: **1행**

| item_id | item_name | item_category |
| --- | --- | --- |
| P012 | 롱 패딩 | OUTER |

**결과 해석**

P012 롱 패딩 1행이 반환됩니다. 구매 기록만 없는 상품을 찾는 쿼리가 아니라 조회·목록·구매 등을 포함한 이벤트 상품 연결 기록 자체가 없는 상품을 찾는 쿼리입니다.

**권장 증빙 파일명:** `results/08_no_event_products.png`

---

### Query 09. 유입 경로별 방문 세션 수 조회

**분류:** GROUP BY + COUNT

**분석 목적:** 유입 출처별 세션 개수를 비교합니다.

**SQL 코드**

```sql
SELECT source, COUNT(*) AS session_count
FROM sessions
GROUP BY source
ORDER BY session_count DESC, source ASC;
```

**작동 원리**

GROUP BY source로 동일한 출처의 세션을 묶고 COUNT(*)로 각 그룹의 행을 셉니다. 결과를 세션 수 내림차순, 동률은 source 오름차순으로 정렬합니다.

**실행 결과 (가상 데이터 기준)**

조회 결과: **5행**

| source | session_count |
| --- | --- |
| google | 4 |
| instagram | 3 |
| naver | 3 |
| (direct) | 2 |
| kakao | 2 |

**결과 해석**

Google 4건, Instagram과 Naver 각 3건, Direct와 Kakao 각 2건입니다. 합계는 14건입니다. 방문 건수만으로 광고 효율을 단정할 수는 없습니다.

**권장 증빙 파일명:** `results/09_source_sessions.png`

---

### Query 10. 카테고리별 판매 수량 및 상품 매출 조회

**분류:** GROUP BY + SUM

**분석 목적:** 상품 카테고리별 판매 수량과 구매 당시의 상품 매출을 집계합니다.

**SQL 코드**

```sql
SELECT p.item_category,
       SUM(ei.quantity) AS total_quantity,
       SUM(ei.quantity * ei.item_price) AS revenue
FROM events AS e
INNER JOIN event_items AS ei ON e.event_id = ei.event_id
INNER JOIN products AS p ON ei.product_id = p.product_id
WHERE e.event_name = 'purchase'
GROUP BY p.item_category
ORDER BY revenue DESC;
```

**작동 원리**

events와 event_items를 event_id로 연결한 다음 products를 product_id로 연결합니다. purchase 이벤트에 한정하고 카테고리별로 COUNT가 아닌 SUM(quantity)를 적용해 판매 수량을 구합니다. 수량과 당시 단가를 곱한 뒤 SUM으로 합산하고 매출 내림차순으로 정렬합니다.

**실행 결과 (가상 데이터 기준)**

조회 결과: **3행**

| item_category | total_quantity | revenue |
| --- | --- | --- |
| OUTER | 2 | 248000 |
| BOTTOM | 2 | 118000 |
| TOP | 3 | 107000 |

**결과 해석**

OUTER 매출 248000원, BOTTOM 118000원, TOP 107000원입니다. 총 상품 매출은 473000원, 판매 수량은 7개입니다. 판매가 없는 ACC는 INNER JOIN과 purchase 조건에 따라 결과에 포함되지 않습니다.

**권장 증빙 파일명:** `results/10_category_revenue.png`

---

### Query 11. 카테고리별 평균 상품 가격 조회

**분류:** GROUP BY + AVG

**분석 목적:** 카테고리별 상품의 현재 평균 단가를 확인합니다.

**SQL 코드**

```sql
SELECT item_category, AVG(price) AS avg_price
FROM products
GROUP BY item_category
ORDER BY avg_price DESC;
```

**작동 원리**

products를 item_category로 그룹화하여 AVG(price)를 계산하고 평균 가격이 높은 순서대로 정렬합니다.

**실행 결과 (가상 데이터 기준)**

조회 결과: **4행**

| item_category | avg_price |
| --- | --- |
| OUTER | 149000.0 |
| BOTTOM | 69000.0 |
| TOP | 40500.0 |
| ACC | 30000.0 |

**결과 해석**

OUTER 149000원, BOTTOM 69000원, TOP 40500원, ACC 30000원입니다. 구매 금액이나 평균 주문 금액(AOV)이 아니라 상품 마스터의 현재 가격 평균입니다.

**권장 증빙 파일명:** `results/11_avg_category_price.png`

---

### Query 12. 구매 이벤트가 발생하지 않은 세션 조회

**분류:** 서브쿼리

**분석 목적:** 구매 완료 행동이 없는 방문 세션을 확인합니다.

**SQL 코드**

```sql
SELECT session_id, user_id, source
FROM sessions
WHERE session_id NOT IN (
    SELECT session_id
    FROM events
    WHERE event_name = 'purchase'
)
ORDER BY session_id;
```

**작동 원리**

안쪽 SELECT로 purchase 이벤트의 session_id 목록을 조회하고, 바깥쪽 SELECT에서 NOT IN으로 해당 세션 ID를 제외합니다. events.session_id는 NOT NULL이므로 현재 스키마에서는 서브쿼리 결과에 NULL이 포함되지 않습니다.

**실행 결과 (가상 데이터 기준)**

조회 결과: **9행**

| session_id | user_id | source |
| --- | --- | --- |
| 2 | 2 | instagram |
| 4 | 4 | google |
| 5 | 5 | instagram |
| 7 | 7 | (direct) |
| 8 | 8 | kakao |
| 9 | 9 | naver |
| 11 | 11 | (direct) |
| 12 | 12 | kakao |
| 14 | 5 | google |

**결과 해석**

구매 세션 5건을 제외한 9세션이 반환됩니다. 동일 사용자가 구매 세션과 비구매 세션을 모두 가질 수 있으므로 구매 이력이 없는 사용자 목록과는 다른 결과입니다.

**권장 증빙 파일명:** `results/12_non_purchase_sessions.png`

---

### Query 13. 롱 패딩 가격 변경 및 검증

**분류:** UPDATE

**분석 목적:** 상품 코드 P012의 현재 가격을 일시적으로 변경하고 결과를 확인합니다.

**SQL 코드**

```sql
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
```

**작동 원리**

BEGIN TRANSACTION으로 작업 범위를 만들고 변경 전 가격을 조회합니다. UPDATE의 SET으로 가격을 189000원으로 바꾸고 WHERE로 P012 상품만 수정합니다. 변경 후 가격을 다시 조회한 뒤 ROLLBACK으로 원본을 복구합니다.

**실행 결과 (가상 데이터 기준)**

변경 전:

| stage | item_id | item_name | price |
| --- | --- | --- | --- |
| before | P012 | 롱 패딩 | 199000 |

변경 후:

| stage | item_id | item_name | price |
| --- | --- | --- | --- |
| after | P012 | 롱 패딩 | 189000 |

**결과 해석**

변경 전 199000원, 변경 후 189000원입니다. ROLLBACK 이후 가격은 다시 199000원이므로 원본 샘플 데이터가 유지됩니다.

**권장 증빙 파일명:** `results/13_update.png`

---

### Query 14. 특정 이벤트 상품 연결 기록 삭제 및 검증

**분류:** DELETE

**분석 목적:** 특정 이벤트에 연결된 상품 기록 1행을 일시적으로 삭제합니다.

**SQL 코드**

```sql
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
```

**작동 원리**

BEGIN TRANSACTION 후 대상 event_item_id=3의 개수를 확인합니다. DELETE와 WHERE를 사용해 해당 연결 기록만 삭제하며, 다시 개수를 확인하고 ROLLBACK합니다.

**실행 결과 (가상 데이터 기준)**

변경 전:

| stage | remaining_rows |
| --- | --- |
| before | 1 |

변경 후:

| stage | remaining_rows |
| --- | --- |
| after | 0 |

**결과 해석**

삭제 전 1행, 삭제 후 0행입니다. 이벤트 자체나 상품 마스터를 삭제하는 것은 아닙니다. ROLLBACK 후 다시 1행이 존재합니다.

**권장 증빙 파일명:** `results/14_delete.png`

---

### Query 15. 이벤트명 인덱스 생성 및 확인

**분류:** CREATE INDEX

**분석 목적:** event_name을 조건으로 반복적으로 검색하는 쿼리의 탐색 효율을 개선할 수 있도록 인덱스를 만듭니다.

**SQL 코드**

```sql
CREATE INDEX IF NOT EXISTS idx_events_event_name ON events(event_name);

-- SQLite3 전용: 인덱스 생성 및 사용 여부 확인
PRAGMA index_list(events);

EXPLAIN QUERY PLAN
SELECT * FROM events
WHERE event_name = 'purchase';
```

**작동 원리**

CREATE INDEX IF NOT EXISTS로 events.event_name에 인덱스를 생성합니다. PRAGMA index_list로 존재 여부를 확인하고 EXPLAIN QUERY PLAN으로 특정 이벤트 검색 시의 실행 계획을 확인합니다.

**실행 결과 (가상 데이터 기준)**

인덱스 목록:

| seq | name | unique | origin | partial |
| --- | --- | --- | --- | --- |
| 0 | idx_events_event_name | 0 | c | 0 |
| 1 | sqlite_autoindex_events_1 | 1 | u | 0 |

실행 계획 예시:

| id | parent | notused | detail |
| --- | --- | --- | --- |
| 3 | 0 | 62 | SEARCH events USING INDEX idx_events_event_name (event_name=?) |

**결과 해석**

idx_events_event_name이 인덱스 목록에 나타납니다. 이 샘플 검증에서는 해당 인덱스를 이용한 SEARCH 실행 계획을 확인했습니다. 실행 계획의 세부 출력은 SQLite 버전이나 데이터 상태에 따라 달라질 수 있습니다.

**권장 증빙 파일명:** `results/15_index.png`

---

## 9. 인덱스와 검색 성능 이해

### 9.1 인덱스란?

인덱스는 특정 컬럼의 값을 기준으로 데이터의 위치를 효율적으로 찾도록 지원하는 데이터베이스의 별도 자료 구조입니다.

인덱스가 없으면 데이터베이스는 특정 조건에 해당하는 행을 찾기 위해 많은 행을 검사할 수 있습니다. 인덱스를 생성하면 해당 컬럼의 값과 데이터 위치를 연결한 구조를 활용하여 필요한 행을 찾을 수 있습니다.

### 9.2 event_name을 인덱스로 선택한 이유

본 프로젝트에는 다음과 같은 조건을 사용하는 여러 쿼리가 존재합니다.

```sql
WHERE event_name = 'purchase'
```

```sql
WHERE event_name = 'view_item'
```

GA4 형태의 데이터 분석에서 purchase, view_item, add_to_cart 등 특정 이벤트를 필터링하는 작업이 반복되므로 events.event_name을 인덱스 대상으로 선택했습니다.

```sql
CREATE INDEX IF NOT EXISTS idx_events_event_name
ON events(event_name);
```

인덱스 명칭과 적용 범위:

| 항목 | 값 |
| --- | --- |
| 인덱스명 | idx_events_event_name |
| 적용 테이블 | events |
| 적용 컬럼 | event_name |
| 인덱스 목적 | 이벤트명 조건 검색 지원 |

### 9.3 실행 계획

```sql
EXPLAIN QUERY PLAN
SELECT * FROM events
WHERE event_name = 'purchase';
```

예상 핵심 출력 예시:

```text
SEARCH events USING INDEX idx_events_event_name (event_name=?)
```

- SEARCH: 해당 조건을 만족하는 데이터를 찾는 실행 계획
- USING INDEX idx_events_event_name: 지정한 인덱스를 이용
- (event_name=?): event_name에 대한 검색 조건을 활용

`EXPLAIN QUERY PLAN`은 실행 시간 자체를 측정하는 명령이 아니라 SQLite가 선택한 실행 전략을 확인하는 기능입니다.

### 9.4 인덱스 사용 시 고려사항

인덱스는 조회에 유리할 수 있으나 추가 저장 공간이 필요하며, 데이터가 INSERT, UPDATE, DELETE되는 과정에서 인덱스도 함께 유지되어야 합니다. 따라서 모든 컬럼에 무조건 인덱스를 생성하는 것이 아니라 반복적으로 검색·조인·정렬에 사용되는 컬럼과 실제 데이터 특성을 고려해야 합니다.

현재 가상 데이터의 events 테이블은 64행으로 작기 때문에 인덱스 적용에 따른 실측 속도 차이를 의미 있게 비교하기 어렵습니다. 본 프로젝트에서는 인덱스의 생성 및 사용 여부를 확인하는 수준으로 실습했습니다.

---

## 10. 검증 및 실행 결과 저장 방법

### 10.1 테이블과 PK 확인

SQLite에 접속하여 테이블 목록과 스키마를 조회합니다.

```sql
.tables
.schema
```

모든 테이블의 컬럼과 PK를 개별적으로 확인할 수도 있습니다.

```sql
PRAGMA table_info(users);
PRAGMA table_info(sessions);
PRAGMA table_info(events);
PRAGMA table_info(products);
PRAGMA table_info(event_items);
```

table_info 결과의 pk 컬럼을 통해 기본키 여부를 확인합니다.

### 10.2 외래키 관계 및 활성화 확인

```sql
PRAGMA foreign_keys = ON;
PRAGMA foreign_keys;
PRAGMA foreign_key_list(sessions);
PRAGMA foreign_key_list(events);
PRAGMA foreign_key_list(event_items);
```

확인해야 할 결과는 다음과 같습니다.

| 테이블 | 확인할 FK 개수 |
| --- | ---: |
| sessions | 1 |
| events | 1 |
| event_items | 2 |
| 합계 | 4 |

`PRAGMA foreign_keys;` 실행 결과가 1이어야 합니다.

### 10.3 존재하지 않는 부모 참조가 차단되는지 검증

이 테스트는 평가 항목에서 요구하는 외래키의 실제 동작 여부를 확인하는 방법입니다. 정상 데이터 입력을 위한 sample_data.sql에는 포함하지 않습니다.

SQLite 대화형 CLI에서 아래 명령을 한 줄씩 실행합니다. 앞서 `.bail on`을 설정했다면 의도적으로 오류를 발생시키는 이 테스트 전에는 `.bail off`를 실행합니다.

```sql
PRAGMA foreign_keys = ON;
PRAGMA foreign_keys;

BEGIN TRANSACTION;

INSERT INTO events (
    session_id,
    event_name,
    event_timestamp
)
VALUES (
    999999,
    'page_view',
    '2026-12-15 10:00:00'
);
```

정상적인 외래키 설정이라면 다음과 같은 오류가 발생합니다.

```text
FOREIGN KEY constraint failed
```

이는 sessions 테이블에 999999번 세션이 없기 때문에 발생합니다. 오류 메시지의 세부 형식과 번호는 SQLite 버전에 따라 다를 수 있습니다.

오류 확인 후 트랜잭션을 종료합니다.

```sql
ROLLBACK;

SELECT COUNT(*) AS invalid_events
FROM events
WHERE session_id = 999999;
```

예상 결과는 0입니다.

마지막으로 전체 외래키 무결성을 확인합니다.

```sql
PRAGMA foreign_key_check;
```

위반 데이터가 없으면 아무 행도 출력되지 않습니다. 따라서 위 결과와 오류 화면을 함께 저장하면 외래키가 실제로 작동하며 잘못된 참조가 데이터베이스에 남지 않았음을 보여줄 수 있습니다.

### 10.4 테이블별 최소 10행 확인

```sql
SELECT 'users' AS table_name, COUNT(*) AS row_count FROM users
UNION ALL
SELECT 'sessions', COUNT(*) FROM sessions
UNION ALL
SELECT 'events', COUNT(*) FROM events
UNION ALL
SELECT 'products', COUNT(*) FROM products
UNION ALL
SELECT 'event_items', COUNT(*) FROM event_items;
```

| table_name | row_count |
| --- | ---: |
| users | 12 |
| sessions | 14 |
| events | 64 |
| products | 12 |
| event_items | 40 |

샘플 데이터 개수는 전체 쿼리 실행 전후에도 동일해야 합니다. Query 13, 14의 데이터 변경은 ROLLBACK되기 때문입니다.

### 10.5 UPDATE 및 DELETE 원본 복구 확인

queries.sql의 모든 SQL을 실행한 후 다음 명령으로 원본 데이터가 유지되었는지 확인합니다.

```sql
SELECT item_id, price
FROM products
WHERE item_id = 'P012';

SELECT COUNT(*) AS remaining_rows
FROM event_items
WHERE event_item_id = 3;
```

예상 결과:

| 확인 지표 | 값 |
| --- | ---: |
| P012 가격 | 199000 |
| event_item_id=3의 행 개수 | 1 |

### 10.6 실행 결과 저장 방법 A – 스크린샷

SQLite CLI에 접속한 후 다음 명령을 사용합니다.

```sql
.headers on
.mode column
.echo on
.read queries.sql
```

개별 쿼리를 복사하여 하나씩 실행하거나 전체 SQL을 실행한 뒤 터미널의 해당 부분을 캡처할 수 있습니다.

캡처 시 다음 내용이 보여야 합니다.

- 쿼리 번호 또는 목적을 알 수 있는 설명
- 실제 실행한 SQL
- 실행 결과 전체 또는 확인 가능한 결과
- UPDATE와 DELETE의 경우 각각 변경 전·후 결과
- 인덱스의 경우 생성 명령, 인덱스 목록 및 검색 실행 계획

권장 캡처 목록:

| 파일명 | 증빙 내용 |
| --- | --- |
| 00_schema.png | 테이블 5개, PK/FK 및 FK 활성화 |
| 00_sample_data.png | 테이블별 최소 10행 데이터 입력 확인 |
| 00_fk_validation.png | 존재하지 않는 부모 참조 거부 확인 |
| 01_purchase_events.png | 구매 이벤트 조회 |
| 02_mobile_sessions.png | 모바일 방문 세션 조회 |
| 03_category_products.png | 상의 상품 조회 |
| 04_price_top5.png | 고가 상품 상위 5개 조회 |
| 05_user_sessions.png | 사용자별 방문 세션 조회 |
| 06_product_view_events.png | 상품 상세 조회 이벤트 정보 |
| 07_purchase_source.png | 구매 이벤트별 유입 경로 |
| 08_no_event_products.png | 상품 이벤트 연결 기록이 없는 상품 |
| 09_source_sessions.png | 유입 경로별 세션 수 |
| 10_category_revenue.png | 카테고리별 매출 및 판매 수량 |
| 11_avg_category_price.png | 카테고리별 평균 상품 가격 |
| 12_non_purchase_sessions.png | 구매가 발생하지 않은 세션 |
| 13_update.png | 상품 가격 변경 전후 결과 |
| 14_delete.png | 이벤트 상품 기록 삭제 전후 결과 |
| 15_index.png | 인덱스 생성 및 실행 계획 |

핵심 쿼리 15개의 실행 결과는 필수 증빙입니다. 나머지 00번 파일들은 평가 항목에 대한 별도의 검증을 보여주기에 유용한 증빙입니다. 과제 원문이 허용하는 텍스트 결과로도 대체할 수 있습니다.

### 10.7 실행 결과 저장 방법 B – 텍스트

일반 터미널에서 프로젝트 폴더로 이동한 후 다음 명령어를 실행합니다.

```bash
mkdir -p results

sqlite3 -bail -echo -header -column ga4_fashion.db \
    < queries.sql \
    > results/all_queries.txt
```

작성된 텍스트 확인:

```bash
cat results/all_queries.txt
```

파일 목록 확인:

```bash
ls -l results
```

명령어 실행이 오류 없이 완료되고, 저장된 파일에 15개 쿼리와 결과가 모두 포함되어 있는지 확인합니다. 인덱스 등 결과를 직접 반환하지 않는 명령은 그 다음 검증 명령의 결과로 증빙할 수 있습니다.

실행 결과 텍스트와 스크린샷은 서로 대체 가능하므로 동일한 결과를 두 형식으로 모두 저장할 필요는 없습니다.

### 10.8 검증 기준 요약

| 검증 항목 | 예상 기준 |
| --- | --- |
| 테이블 수 | 5개 |
| PK 수 | 5개(각 테이블 1개) |
| FK 수 | 4개 |
| FK 활성화 | 1 |
| 각 테이블 데이터 수 | 12 / 14 / 64 / 12 / 40 |
| FK 위반 입력 | FOREIGN KEY constraint failed |
| FK 전체 검사 | 결과 없음 |
| 15개 쿼리 실행 | 오류 없음 |
| 가격 변경 전후 | 199000 → 189000, ROLLBACK 후 199000 |
| 기록 삭제 전후 | 1 → 0, ROLLBACK 후 1 |
| 인덱스 | idx_events_event_name 존재 및 실행 계획 확인 |

검증 기준은 가상 데이터와 스키마를 SQLite 엔진에서 재현한 결과입니다. 제출 전 실제 로컬 환경의 실행 및 캡처 여부를 한 번 더 확인합니다.

---

## 11. 오류 해결 및 데이터베이스 초기화

### 11.1 읽기 전용 데이터베이스 오류

발생 가능한 오류:

```text
Runtime error: attempt to write a readonly database (8)
```

샘플 데이터를 입력하는 과정에서 실제로 이 오류가 보고되었으며, 이후 해결되었습니다. 이 오류는 INSERT 문법 자체의 오류라기보다 해당 데이터베이스에 쓰기 작업을 수행할 수 없는 연결 상태 또는 파일·폴더 권한 등에서 발생할 수 있습니다.

#### 점검 방법 1 – 데이터베이스 연결 상태

SQLite CLI에서 다음 명령을 실행합니다.

```sql
.databases
PRAGMA query_only;
```

연결 경로가 의도한 프로젝트와 일치하는지, query_only가 1인지 확인합니다. query_only 설정만 문제인 경우 아래 명령으로 해제할 수 있습니다.

```sql
PRAGMA query_only = OFF;
```

단, 실제 파일이 읽기 전용으로 열린 경우 query_only를 OFF로 바꾸는 것만으로는 해결되지 않습니다.

#### 점검 방법 2 – 파일 및 프로젝트 폴더 권한

SQLite를 종료합니다.

```sql
.quit
```

일반 터미널에서 실행합니다.

```bash
pwd
ls -l ga4_fashion.db
ls -ld .
```

SQLite는 데이터베이스 파일뿐 아니라 쓰기 처리를 위한 임시 저널 파일 등의 생성에도 폴더 쓰기 권한이 필요할 수 있습니다.

본인이 소유한 파일에 쓰기 권한이 없다면 권한을 확인한 후 필요한 경우에만 다음 명령을 사용합니다.

```bash
chmod u+rw ga4_fashion.db
```

본인이 소유한 프로젝트 디렉터리에 쓰기 권한이 없는 경우:

```bash
chmod u+w .
```

다시 SQLite에 접속합니다.

```bash
sqlite3 ga4_fashion.db
```

입력된 데이터 개수를 먼저 확인한 뒤, 샘플 데이터가 입력되지 않은 상태에서만 다시 실행합니다.

```sql
SELECT COUNT(*) FROM users;
.read sample_data.sql
```

실제 오류의 해결에 사용한 구체적인 조치는 본인의 환경에 따라 다르므로, 평가 시 본인이 실제로 수행한 해결 방법을 설명합니다.

### 11.2 테이블이 이미 존재하는 오류

```text
table users already exists
```

**원인:** 기존 데이터베이스에 이미 테이블이 생성되었는데 schema.sql을 다시 실행했습니다.

**해결:** 기존 테이블을 그대로 사용하거나 전체 초기화 후 schema.sql을 한 번만 실행합니다.

### 11.3 PRIMARY KEY 또는 UNIQUE 오류

```text
UNIQUE constraint failed: users.user_id
```

**원인:** 동일한 PK 또는 UNIQUE 값이 이미 들어 있는 상태에서 동일한 샘플 데이터를 다시 입력했습니다.

**해결:** 기존 데이터 개수를 확인하고 이미 정상 입력되었다면 sample_data.sql을 반복 실행하지 않습니다.

### 11.4 존재하지 않는 테이블 오류

```text
no such table: users
```

**원인:** 스키마를 아직 생성하지 않았거나 다른 빈 데이터베이스 파일에 접속했습니다.

**해결:**

```sql
.databases
.tables
```

올바른 데이터베이스 경로를 확인하고 빈 DB에서 schema.sql을 먼저 실행합니다.

### 11.5 외래키 오류

```text
FOREIGN KEY constraint failed
```

**원인:** 자식 테이블이 아직 존재하지 않는 부모 데이터의 키를 참조했습니다.

**해결:** 부모 데이터의 존재 여부를 확인하고 부모 테이블에서 자식 테이블 순서로 데이터를 입력합니다.

```sql
PRAGMA foreign_key_list(events);
PRAGMA foreign_key_check;
```

의도적인 외래키 오류 테스트의 경우 오류 발생이 기대되는 정상적인 동작입니다.

### 11.6 SQL 파일을 읽을 수 없는 오류

**원인:** 현재 작업 경로와 SQL 파일의 저장 위치가 다르거나 파일명이 잘못되었습니다.

일반 터미널에서 경로를 확인합니다.

```bash
pwd
ls -l
```

SQLite CLI에서는 SQL 파일이 현재 디렉터리에 존재할 때 다음 명령을 사용합니다.

```sql
.read sample_data.sql
```

파일이 다른 폴더에 있다면 해당 위치에서 실행하거나 올바른 상대 경로를 지정합니다.

### 11.7 전체 초기화 – 테이블과 데이터 및 인덱스 제거

SQLite3는 파일 기반 DB입니다. 접속을 종료했다가 다시 열어도 이전 테이블과 데이터는 유지됩니다.

처음부터 스키마를 재생성하고 샘플 데이터를 다시 입력하기 위해서는 먼저 DB 파일을 초기화해야 합니다.

**권장 방법: 기존 DB를 백업한 뒤 새 데이터베이스 생성**

SQLite CLI와 해당 DB를 사용하는 다른 연결을 모두 종료합니다.

```sql
.quit
```

일반 터미널에서 기존 파일을 백업합니다.

```bash
mv ga4_fashion.db "ga4_fashion_backup_$(date +%Y%m%d_%H%M%S).db"
```

정상적으로 종료된 실습용 DB에 대해 실행하며, 백업 파일의 존재 여부를 확인합니다.

```bash
ls -l
```

새 DB 파일을 생성합니다.

```bash
sqlite3 ga4_fashion.db
```

```sql
.tables
```

결과가 없는 상태가 초기화된 데이터베이스입니다.

이후 다시 생성하고 실행합니다.

```sql
.read schema.sql
.read sample_data.sql
.headers on
.mode column
.echo on
.read queries.sql
```

기존 데이터가 전혀 필요 없고 삭제 대상이 확실한 경우에 한해 일반 터미널에서 `rm ga4_fashion.db`로 삭제할 수도 있습니다. 단, 해당 명령은 데이터베이스 전체를 삭제하기 때문에 복구하기 어려우므로 백업 방법을 권장합니다.

### 11.8 데이터만 초기화 – 테이블 구조 유지

테이블 구조와 인덱스를 유지하면서 샘플 데이터만 새로 입력하려면 자식 테이블에서 부모 테이블 순서로 삭제합니다.

```sql
PRAGMA foreign_keys = ON;

BEGIN TRANSACTION;

DELETE FROM event_items;
DELETE FROM events;
DELETE FROM sessions;
DELETE FROM products;
DELETE FROM users;

COMMIT;
```

이후 sample_data.sql을 다시 실행합니다.

```sql
.read sample_data.sql
```

| 구분 | DB 파일 전체 초기화 | 데이터만 초기화 |
| --- | --- | --- |
| 테이블 구조 | 새로 생성 | 유지 |
| 데이터 | 제거 | 제거 |
| 인덱스 | 새로 생성 | 유지 |
| SQL 스크립트 | 유지 | 유지 |

---

## 12. 평가 항목별 설명

### 12.1 항목 1 – 필수 기능 구현 및 검증

| 평가 질문 | 설명 및 검증 방법 |
| --- | --- |
| 최소 4개 테이블과 각각의 PK가 존재하는가? | 5개 테이블과 각각의 INTEGER PRIMARY KEY를 설계했습니다. .tables와 .schema로 확인할 수 있습니다. |
| FK를 이용한 1:N 관계가 2개 이상 존재하며 잘못된 참조가 막히는가? | 4개 FK를 적용했습니다. PRAGMA foreign_keys를 활성화한 후 존재하지 않는 session_id를 INSERT하여 실제 차단 여부를 확인할 수 있습니다. |
| 각 테이블에 최소 10행 이상 존재하는가? | 12, 14, 64, 12, 40행으로 구성했습니다. COUNT(*)로 확인합니다. |
| 핵심 범주를 포함한 SQL 15개가 작성되었는가? | 기본 조회 4, 조인 4, 집계 3, 서브쿼리 1, 수정·삭제 2, 인덱스 1개를 작성했습니다. |
| 각 쿼리의 실행 결과가 저장되어 있는가? | queries.sql을 실행하고 results 폴더의 각 쿼리 캡처 또는 all_queries.txt를 확인합니다. 실제 파일 저장 및 첨부 여부는 제출 전에 확인합니다. |

### 12.2 항목 2 – 테이블 설계 및 데이터 타입

#### Q. 테이블을 왜 나누었는가?

사용자, 세션, 이벤트, 상품은 서로 다른 종류와 단위의 데이터입니다. 각각을 테이블로 분리하여 기본 정보의 중복을 줄이고 관리 효율성을 높였습니다. 이벤트와 상품을 연결하는 event_items 테이블을 별도로 두어 하나의 구매 이벤트에 여러 상품이 포함될 수 있도록 설계했습니다.

#### Q. FK를 사용한 1:N 관계가 실제로 어떤 의미인가?

한 사용자가 여러 번 쇼핑몰에 방문할 수 있으며, 한 번의 방문 세션에서 여러 행동 이벤트가 발생할 수 있다는 의미입니다. 예를 들어 사용자 1번은 sessions 테이블에서 세션 1번과 13번을 갖습니다. 동일한 외래키가 여러 세션 행에 등장할 수 있기 때문에 1:N 관계를 표현할 수 있습니다.

#### Q. 컬럼 타입을 왜 이렇게 선택하였는가?

정수형 식별자, 수량, 원화 가격에는 INTEGER를 사용했습니다. 상품명, 이벤트명, 유입 경로와 상품 코드 같은 문자열 정보에는 TEXT를 사용했습니다. SQLite의 날짜 저장 방식을 고려해 동일한 형식의 TEXT로 시간 데이터를 보관했습니다.

#### Q. 왜 event_name에 인덱스를 생성하였는가?

GA4 분석에서는 특정 이벤트명 조건을 반복하여 조회하므로 event_name을 검색 대상으로 선택했습니다. CREATE INDEX로 인덱스를 만들고 EXPLAIN QUERY PLAN에서 인덱스가 검색 시 사용되는지 확인할 수 있습니다.

### 12.3 항목 3 – 관계형 데이터베이스 및 SQL 이해

#### Q. 데이터베이스와 엑셀의 차이는 무엇인가?

일반적인 엑셀 시트는 셀과 시트의 값 및 수식 중심으로 관리하는 반면, 관계형 데이터베이스는 테이블 구조와 키, 제약조건을 이용하여 데이터 간 관계와 무결성을 관리하고 SQL로 여러 테이블의 데이터를 연결할 수 있습니다. 엑셀 역시 참조나 데이터 모델 기능을 제공하지만, 본 과제에서는 관계와 무결성을 DBMS 차원에서 관리한다는 차이에 초점을 맞췄습니다.

| 구분 | 일반적인 엑셀 시트 | 관계형 데이터베이스 |
| --- | --- | --- |
| 저장 단위 | 셀, 행, 시트 | 행, 컬럼, 테이블 |
| 연결 방식 | 셀·시트 참조, 수식 등 | PK, FK, JOIN |
| 데이터 무결성 | 별도 검증 설정 또는 관리 필요 | DBMS 제약조건 |
| 조회 및 분석 | 필터, 수식, 피벗 테이블 | SQL |
| 변경 관리 | 셀·행 편집 | 트랜잭션, SQL 명령 |

#### Q. PK와 FK의 역할은 어떻게 다른가?

PK는 하나의 테이블에서 각 행을 고유하게 식별합니다. FK는 다른 테이블의 키를 참조하도록 설정하며 테이블 간 연결과 참조 무결성 유지에 사용합니다. 본 프로젝트의 users.user_id는 PK이고 sessions.user_id는 FK입니다.

#### Q. INNER JOIN과 LEFT JOIN의 차이는 무엇인가?

INNER JOIN은 두 테이블에서 ON 조건이 일치하는 행만 결과에 포함합니다. LEFT JOIN은 왼쪽 테이블의 모든 행을 포함하며 오른쪽에서 일치하지 않는 경우 오른쪽 컬럼을 NULL로 표시합니다.

| 조인 | 실제 쿼리 | 결과 |
| --- | --- | --- |
| INNER JOIN | Query 05 | 사용자별 세션 14행 |
| LEFT JOIN | Query 08 | 연결된 이벤트 상품 기록이 없는 P012 상품 |

Query 08에서는 LEFT JOIN과 IS NULL을 조합하여 연결 대상이 존재하지 않는 상품을 찾아냅니다. IS NULL 조건을 사용하기 전 LEFT JOIN 결과에는 이벤트에 연결된 상품과 연결 기록이 없는 상품이 모두 포함됩니다.

#### Q. GROUP BY와 집계 함수는 무엇인가?

GROUP BY는 동일한 기준값을 가진 여러 행을 하나의 그룹으로 구분하기 위한 구문입니다. COUNT는 개수, SUM은 합계, AVG는 평균을 계산하며 그룹별로 적용할 수 있습니다.

| 집계 함수 | 쿼리 | 예시 |
| --- | --- | --- |
| COUNT(*) | Query 09 | 유입 출처별 방문 세션 수 |
| SUM | Query 10 | 카테고리별 판매 수량 및 상품 매출 |
| AVG | Query 11 | 카테고리별 평균 상품 가격 |

#### Q. SELECT와 ORDER BY의 차이는 무엇인가?

SELECT는 어떤 컬럼이나 계산 결과를 출력할지 결정합니다. ORDER BY는 최종 결과의 행들을 어떤 기준으로 정렬할지 결정합니다. ASC는 오름차순이며 기본값이고 DESC는 내림차순입니다. ORDER BY를 사용하지 않은 경우 행의 반환 순서를 보장할 수 없습니다.

```sql
SELECT item_name, price
FROM products
ORDER BY price DESC
LIMIT 5;
```

위 쿼리는 상품명과 가격을 선택한 후 가격이 높은 순서대로 정렬하고 상위 5개만 조회합니다.

### 12.4 항목 4 – 문제 해결 및 복잡한 쿼리 설명

#### 가장 복잡한 쿼리 예시 – Query 10

카테고리별 판매 수량과 상품 매출을 계산하는 쿼리는 세 개 테이블의 관련 데이터가 필요합니다.

```mermaid
flowchart TD
    A["events"] --> B["event_items와 event_id로 JOIN"]
    B --> C["products와 product_id로 JOIN"]
    C --> D["purchase 이벤트만 WHERE로 선택"]
    D --> E["item_category 기준 GROUP BY"]
    E --> F["SUM quantity / SUM quantity × item_price"]
    F --> G["매출 기준 ORDER BY DESC"]
```

논리적인 SQL 처리 흐름:

1. FROM으로 events 테이블을 선택합니다.
2. event_items와 event_id로 연결하여 구매 수량과 당시 단가 정보를 얻습니다.
3. products와 product_id로 연결하여 상품 카테고리를 구합니다.
4. WHERE 조건으로 구매 이벤트만 남깁니다.
5. GROUP BY로 카테고리 단위의 그룹을 생성합니다.
6. SUM으로 판매 수량과 상품 매출을 집계합니다.
7. ORDER BY로 매출이 높은 카테고리부터 결과를 출력합니다.

첫 번째 구매인 ORDER_001의 상품 연결 기록을 기준으로 계산하면, P001 티셔츠 2개(58000원)와 P002 팬츠 1개(59000원)의 상품 매출이 각각 해당 카테고리에 반영됩니다.

최종 결과는 OUTER 248000원, BOTTOM 118000원, TOP 107000원이며 전체 상품 매출은 473000원입니다.

#### 미션 수행 과정에서 발생한 어려움

샘플 데이터를 삽입하는 과정에서 SQLite의 읽기 전용 데이터베이스 오류가 발생했습니다. 이를 해결하기 위해 SQL 문법의 오류인지 또는 데이터베이스 접근 권한과 연결 상태의 문제인지 구분하는 것이 필요했습니다. 해당 오류는 이후 해결되었으며, 파일 기반 DB에서는 파일과 폴더 권한도 중요한 실행 환경의 요소임을 확인했습니다.

오류에 대한 일반적인 점검 방법은 11.1절에 정리했습니다. 정확한 해결 조치는 실제로 수행한 방법에 맞춰 설명합니다.

---

## 13. 최종 제출물 및 검수

### 13.1 필수 제출물

- schema.sql: 스키마 생성 SQL 스크립트
- sample_data.sql: 데이터 입력 SQL 스크립트
- queries.sql: 필수 핵심 쿼리 15개
- results/: 모든 핵심 쿼리의 실행 결과 캡처 또는 텍스트

README.md는 프로젝트 설명과 실행 가이드, 데이터베이스 구조 및 분석 결과를 정리한 보조 자료입니다.

### 13.2 선택 자료

- 생성된 ga4_fashion.db 파일
- ERD 다이어그램
- 데이터 정의서 이미지
- 5개 테이블의 전체 샘플 데이터 이미지

ERD는 이 문서 내 Mermaid 다이어그램으로도 확인할 수 있습니다.

### 13.3 과제 요구사항 검수표

| 요구사항 | 구현 기준 | 확인 방법 |
| --- | --- | --- |
| 로컬 DB 사용 | SQLite3 | SQLite CLI 실행 |
| 최소 4개 테이블 | 5개 | .tables |
| 각 테이블에 PK | 5개 | .schema |
| 최소 2개 FK 1:N 관계 | 4개 | PRAGMA foreign_key_list |
| NOT NULL, UNIQUE | 정의됨 | .schema |
| 참조 무결성 | FK 활성화 | 의도적 FK 위반 테스트 |
| 각 테이블 10행 이상 | 12 / 14 / 64 / 12 / 40 | COUNT(*) |
| 기본 조회 4개 이상 | Query 01~04 | SELECT, WHERE, ORDER BY, LIMIT |
| 조인 4개 이상 | Query 05~08 | INNER JOIN 3개, LEFT JOIN 1개 |
| 집계 3개 이상 | Query 09~11 | GROUP BY 및 COUNT, SUM, AVG |
| 서브쿼리 1개 이상 | Query 12 | NOT IN + 서브쿼리 |
| 수정 및 삭제 2개 이상 | Query 13~14 | UPDATE, DELETE 및 변경 검증 |
| 인덱스 1개 이상 | Query 15 | CREATE INDEX |
| 쿼리별 설명 | SQL 주석 | queries.sql |
| 실행 결과 첨부 | 스크린샷 또는 텍스트 | results/ 확인 |
| 고급 기능 제한 | 미사용 | SQL 파일 확인 |

### 13.4 제출 전 체크리스트

- [ ] 프로젝트 폴더에 schema.sql, sample_data.sql, queries.sql 파일이 존재하는지 확인
- [ ] 빈 데이터베이스에 schema.sql이 오류 없이 실행되는지 확인
- [ ] sample_data.sql이 오류 없이 실행되는지 확인
- [ ] 테이블 5개와 PK 및 FK 설정을 확인
- [ ] 존재하지 않는 부모 참조가 실제로 거부되는지 확인
- [ ] 테이블별 데이터 개수가 10행 이상인지 확인
- [ ] queries.sql의 핵심 15개 쿼리를 모두 실행
- [ ] 모든 쿼리에 한 줄 설명이 포함되어 있는지 확인
- [ ] UPDATE와 DELETE의 변경 전후 결과를 확인
- [ ] ROLLBACK 후 원본 데이터가 유지되는지 확인
- [ ] 인덱스 생성 여부와 검색 실행 계획 확인
- [ ] results 폴더에 실행 결과 15개가 빠짐없이 저장되어 있는지 확인
- [ ] README.md와 실제 파일명 및 실행 결과가 일치하는지 확인

---

## 14. 프로젝트 한계 및 개선 방향

### 14.1 현재 구현 범위

이 프로젝트는 관계형 데이터베이스와 기본 SQL 학습을 위한 과제로 다음 범위를 구현했습니다.

- SQLite3 기반 로컬 데이터베이스
- 학습용 GA4 형태의 가상 데이터
- 사용자, 세션, 이벤트, 상품 간 관계 모델링
- 제약조건 및 데이터 무결성
- 기본 조회, 조인, 집계, 서브쿼리
- 트랜잭션을 활용한 변경 실습
- 인덱스 생성 및 실행 계획 확인

### 14.2 한계

- 실제 GA4 수집 데이터가 아니므로 가상 데이터의 매출과 사용자 행동 수치를 실제 마케팅 성과로 해석할 수 없습니다.
- 실제 GA4 Export 스키마의 중첩 필드, 이벤트 파라미터, 사용자 속성 등을 모두 구현하지 않은 학습용 관계형 구조입니다.
- 이벤트 종류와 데이터 규모가 제한적입니다.
- 상품 매출은 수량 × 이벤트 발생 당시 상품 단가로 계산하며 세금, 배송료, 환불, 별도의 할인 처리 등은 포함하지 않습니다.
- 스키마에는 외래키와 주요 제약조건을 정의했지만 모든 비즈니스 규칙(이벤트 순서, 구매 거래 ID 필수 여부 등)을 제약조건으로 강제하지는 않습니다.
- 소규모 데이터로 인덱스의 실제 시간 성능 개선 정도를 측정하지는 않았습니다.
- 백엔드 프레임워크 및 UI는 구현 범위에 포함하지 않았습니다.

### 14.3 향후 개선 방향

| 개선 방향 | 내용 |
| --- | --- |
| 고객 구매 전환 분석 | 세션별 구매 전환 여부, 구매 퍼널 단계별 이탈 분석 |
| 상품별 성과 | 상품 조회 수, 장바구니 추가 수, 판매 수량 및 매출 분석 |
| 캠페인 분석 | source, medium, campaign 조합별 성과 비교 |
| 데이터 품질 | 이벤트별 필수 필드와 날짜 형식 등 추가 데이터 검증 |
| 성능 검증 | 더 큰 데이터로 인덱스 적용 전후의 조회 실행 계획과 성능 측정 |
| 데이터 확장 | 데이터베이스 또는 분석 도구에 적합한 형태로 GA4 이벤트 모델 확장 |

보너스 과제인 동일 요구사항의 JOIN·서브쿼리 비교 및 별도의 핵심 지표 미니 리포트는 추가 학습 과제로 확장할 수 있습니다. 외래키 위반 테스트는 필수 평가 기준에 따른 검증 방법으로 본 문서에 포함하였습니다.

### 14.4 마무리

본 프로젝트는 데이터를 단순히 저장하는 것에서 나아가, 사용자·세션·이벤트·상품 간 관계를 설계하고 그 관계를 SQL에 활용하여 서비스의 구체적인 분석 요구사항을 해결하는 과정을 구현했습니다.

관계형 데이터 모델의 의미를 실제 도메인으로 이해하고, SQL을 활용해 필요한 데이터를 조회·집계·관리하는 기초를 익히는 것을 핵심 학습 성과로 합니다.
