# Additional Study Summary
## SQLite3 · 관계형 데이터베이스 추가 학습 정리

> Codyssey — 의류 이커머스 GA4 데이터베이스 실습
>
> 기존 과제에서 사용한 SQL과 데이터 모델을 바탕으로 검색 성능, 집계, 이력 관리, ERD, 자동 증가 키, 날짜 연산의 원리를 추가로 정리한다.

---

## 목차

1. 풀 스캔(Full Table Scan)
2. 인덱스(Index)의 원리와 주의사항
3. 집계 함수(Aggregate Function)와 GROUP BY
4. 도서 대출과 이력 관리
5. 식별 관계와 비식별 관계 — GA4 ERD 수정
6. AUTOINCREMENT — 삭제 및 갱신 이슈
7. SQLite 날짜(Date) 연산 처리 과정
8. 핵심 개념 요약 및 실습 체크리스트
9. 참고 자료

> 문서의 그래프와 ERD는 Mermaid 문법으로 작성했다. GitHub에서 Markdown 파일을 열면 시각화된다. Mermaid를 지원하지 않는 편집기에서는 코드로 표시될 수 있으며, 각 그래프 아래의 표와 설명으로도 내용을 확인할 수 있다. 예제의 임시 데이터는 실제 GA4 원본 데이터가 아니다.

---

## 1. 풀 스캔(Full Table Scan)

### 1.1 정의

풀 스캔은 데이터베이스가 테이블 전체의 행을 읽으면서 조건에 맞는 데이터를 찾는 방식이다.

예를 들어 다음 SQL은 GA4 이벤트 중 구매 이벤트만 조회한다.

```sql
SELECT *
FROM events
WHERE event_name = 'purchase';
```

`event_name`에 활용할 인덱스가 없다면, 데이터베이스는 일반적으로 각 행의 이벤트 이름을 비교하여 구매 이벤트를 찾아야 한다.

### 1.2 풀 스캔의 처리 과정

다음은 실제 프로젝트와 동일한 컬럼명을 사용한 **설명용 예시**이다.

| event_id | event_name | 비교 결과 |
| ---: | --- | --- |
| 1 | session_start | 불일치 |
| 2 | page_view | 불일치 |
| 3 | purchase | 일치 |
| 4 | view_item | 불일치 |
| 5 | add_to_cart | 불일치 |
| 6 | purchase | 일치 |

```mermaid
flowchart TD
    Q["WHERE event_name = 'purchase'"] --> A["1행: session_start — 불일치"]
    A --> B["2행: page_view — 불일치"]
    B --> C["3행: purchase — 결과에 포함"]
    C --> D["4행: view_item — 불일치"]
    D --> E["5행: add_to_cart — 불일치"]
    E --> F["6행: purchase — 결과에 포함"]
    F --> R["검색 결과: event_id 3, 6"]
    style C fill:#d1e7dd,stroke:#198754,color:#183c2b
    style F fill:#d1e7dd,stroke:#198754,color:#183c2b
```

- 첫 번째 행에서 조건에 맞는 데이터를 찾지 못하더라도 다음 행을 확인한다.
- 중간에 구매 이벤트를 발견해도 다른 구매 이벤트가 더 있는지 확인해야 한다.
- 이 예제처럼 모든 일치 행이 필요하면 끝까지 탐색한다.
- 행의 수가 증가할수록 확인해야 하는 데이터량도 일반적으로 증가한다.

### 1.3 풀 스캔이 항상 나쁜 것은 아니다

| 상황 | 적합할 수 있는 이유 |
| --- | --- |
| 테이블 행이 매우 적은 경우 | 인덱스를 거쳐 데이터를 읽는 것보다 전체를 읽는 비용이 작을 수 있다. |
| 대부분의 행을 조회하는 경우 | 전체를 순차적으로 읽는 편이 효율적일 수 있다. |
| 적절한 인덱스가 없는 경우 | 모든 행을 비교하는 방식이 필요할 수 있다. |
| 소수의 특정 행을 반복 조회하는 경우 | 인덱스를 활용하는 것이 일반적으로 유리하다. |

실제 실행 방식은 SQLite의 쿼리 플래너가 예상 비용을 고려하여 선택한다. 인덱스가 있어도 풀 스캔이 선택될 수 있다.

### 1.4 SQLite에서 풀 스캔 확인하기

**기존 프로젝트 DB에서 실행한다.** 인덱스를 삭제하거나 데이터를 변경하지 않는 실습이다.

터미널:

```bash
sqlite3 ga4_fashion.db
```

SQLite 실행 화면:

```sql
.headers on
.mode column

EXPLAIN QUERY PLAN
SELECT *
FROM events NOT INDEXED
WHERE event_name = 'purchase';
```

예상 실행 계획의 핵심 부분:

```text
SCAN events
```

- `EXPLAIN QUERY PLAN`: SQLite가 쿼리를 어떤 방식으로 실행할지 보여준다.
- `NOT INDEXED`: SQLite 전용 문법으로, 이 조회에서 해당 테이블의 일반 인덱스 사용을 제한한다.
- `SCAN events`: events 테이블에 대해 스캔 방식이 선택되었다는 의미이다.
- 실행 계획은 실제 실행 시간이나 정확한 방문 행 수를 측정한 결과가 아니다.

**캡처 권장:** SQL과 `SCAN events`가 함께 표시되도록 터미널 화면을 저장한다.

---

## 2. 인덱스(Index)의 원리와 주의사항

### 2.1 정의

인덱스는 특정 컬럼의 값을 정렬된 검색 구조에 저장하고 원본 행을 식별할 수 있는 정보와 연결하여, 전체 데이터를 하나씩 읽지 않고도 필요한 행을 효율적으로 찾도록 돕는 데이터베이스 구조이다.

책의 뒤쪽에 있는 찾아보기(색인)와 비슷하다. 특정 단어를 찾기 위해 모든 페이지를 읽는 대신, 색인에서 단어와 관련된 페이지를 확인한다.

SQLite의 일반적인 인덱스는 B-tree 계열 구조를 사용한다. 현재 프로젝트의 일반 rowid 테이블에서는 인덱스 키와 행을 식별하는 rowid가 연결된다. rowid는 논리적인 행 식별자이지 물리적 메모리 주소가 아니다.

### 2.2 인덱스 생성 전과 후

```mermaid
flowchart TB
    Q["구매 이벤트 검색"] --> N["인덱스 없는 조회"]
    Q --> I["인덱스를 사용하는 조회"]
    N --> S["테이블 전체 행 확인"]
    S --> C["event_name 조건 비교"]
    C --> R1["purchase 행 반환"]
    I --> B["event_name 인덱스 탐색"]
    B --> K["purchase 키와 연결된 rowid 확인"]
    K --> T["해당 원본 행 조회"]
    T --> R2["purchase 행 반환"]
    style N fill:#fce8d5,stroke:#b45309,color:#452b17
    style I fill:#dbeafe,stroke:#2563eb,color:#173b77
```

동일한 6개 이벤트를 개념적으로 표현한 인덱스이다.

| 정렬된 인덱스 키(event_name) | 연결된 rowid(설명용) |
| --- | ---: |
| add_to_cart | 5 |
| page_view | 2 |
| purchase | 3 |
| purchase | 6 |
| session_start | 1 |
| view_item | 4 |

```mermaid
flowchart LR
    A["검색 조건: purchase"] --> B["정렬된 인덱스에서 키 탐색"]
    B --> C["purchase / rowid 3"]
    B --> D["purchase / rowid 6"]
    C --> E["events 원본 행 3"]
    D --> F["events 원본 행 6"]
    E --> G["조회 결과"]
    F --> G
```

> 그림은 검색 원리를 단순화한 것이다. 실제 B-tree 노드와 페이지 구성, 탐색 비용은 데이터의 분포와 저장 구조에 따라 달라진다.

### 2.3 현재 GA4 프로젝트의 인덱스

Query 15에서 생성한 인덱스:

```sql
CREATE INDEX IF NOT EXISTS idx_events_event_name
ON events(event_name);
```

| 구성 | 의미 |
| --- | --- |
| CREATE INDEX | 인덱스를 생성한다. |
| IF NOT EXISTS | 같은 이름의 인덱스가 이미 존재하면 새로 만들지 않는다. |
| idx_events_event_name | 인덱스 객체의 이름이다. |
| ON events(event_name) | events 테이블의 event_name을 인덱스 키로 사용한다. |

실행하더라도 `events` 테이블에 새로운 컬럼이 추가되지 않는다. 원래 테이블의 행 순서, 이벤트 이름이나 PK 값이 변경되는 것도 아니다. 테이블과 별도의 인덱스 구조가 데이터베이스에 저장된다.

`event_name`은 문자열 컬럼이므로 숫자뿐 아니라 문자열 값도 인덱스 키로 사용될 수 있음을 보여주는 사례이다. 일반 인덱스에서는 같은 이벤트 이름이 여러 행에 존재해도 된다. 중복을 금지하는 `UNIQUE INDEX`와는 목적이 다르다.

### 2.4 인덱스 생성 및 사용 확인

```sql
-- 1. 해당 테이블에 연결된 인덱스 목록 확인
PRAGMA index_list(events);

-- 2. 특정 인덱스의 컬럼 확인
PRAGMA index_info(idx_events_event_name);

-- 3. 실제 조회의 실행 계획 확인
EXPLAIN QUERY PLAN
SELECT *
FROM events
WHERE event_name = 'purchase';
```

인덱스가 선택되었을 때 예상되는 실행 계획의 핵심:

```text
SEARCH events USING INDEX idx_events_event_name (event_name=?)
```

| 실행 계획 | 해석 |
| --- | --- |
| SCAN events | 테이블 스캔 방식 |
| SEARCH events USING INDEX ... | 인덱스를 사용하여 조건에 해당하는 일부 행을 찾는 방식 |

SQLite 버전, 데이터 분포, 통계 및 쿼리 조건에 따라 실행 계획은 달라질 수 있다. 기존 README에 기록된 실습에서는 해당 인덱스를 사용하는 계획이 확인되었지만, 64행의 샘플 데이터로 유의미한 실행 시간 개선까지 증명한 것은 아니다.

**캡처 권장:** `PRAGMA index_list` 결과와 인덱스를 사용하는 `EXPLAIN QUERY PLAN` 결과를 저장하고 1장의 풀 스캔 결과와 비교한다.

### 2.5 어떤 컬럼에 인덱스를 설정하면 좋은가?

인덱스는 **조회에서 자주 검색·조인·정렬에 사용되며 변경이 비교적 적은 컬럼**을 우선 검토한다. 변경 빈도만으로 결정하지 않고, 조회 횟수와 데이터 선택성을 함께 고려한다.

| 컬럼 | 후보 여부 | 이유 |
| --- | --- | --- |
| events.event_name | 검토 가능 | 구매·조회·장바구니 행동 조건이 반복된다. 다만 이벤트 종류가 적거나 특정 이벤트가 대부분을 차지하면 효과가 제한될 수 있다. |
| events.session_id | 검토 가능 | 세션별 이벤트 검색과 FK 조인에 사용된다. |
| events.event_timestamp | 검토 가능 | 날짜 범위 조회와 시간순 정렬에 활용될 수 있다. |
| products.item_id | 이미 제약조건 확인 | UNIQUE 제약조건이 있다면 그에 필요한 인덱스 구조가 이미 만들어진다. |
| products.price | 상황에 따라 다름 | 가격 범위 검색과 정렬에 도움이 될 수 있지만, 가격 변경 시 인덱스 유지 비용이 발생한다. |
| users.user_id | 중복 생성 불필요 | 현재 설계의 INTEGER PRIMARY KEY는 테이블 rowid와 연결되어 자체적으로 효율적인 키 조회가 가능하다. |

**선택성(Selectivity):** 검색 조건에 맞는 행이 전체 데이터에서 얼마나 적은지를 고려하는 개념이다. 특정 키워드로 소수의 행만 찾는다면 인덱스 활용 효과가 커질 가능성이 있다.

### 2.6 인덱스의 주의사항

```mermaid
flowchart TD
    I["인덱스 추가"] --> A["조회: 필요한 데이터 탐색에 활용"]
    I --> B["저장 공간: 인덱스 데이터 추가"]
    I --> C["INSERT: 인덱스 엔트리 추가"]
    I --> D["DELETE: 인덱스 엔트리 제거"]
    I --> E["UPDATE: 해당 키 변경 시 인덱스 갱신"]
    A --> F["조회 성능 개선 가능"]
    B --> G["저장 및 쓰기 비용 증가 가능"]
    C --> G
    D --> G
    E --> G
```

| 주의사항 | 설명 |
| --- | --- |
| 저장 공간 | 인덱스 자체도 DB 파일의 공간을 사용한다. |
| INSERT 비용 | 행을 추가하면 관련 인덱스도 유지해야 한다. |
| DELETE 비용 | 행을 삭제하면 관련 인덱스 정보도 제거해야 한다. |
| UPDATE 비용 | 인덱스 대상 컬럼의 값이 바뀌면 해당 인덱스 키도 갱신된다. |
| 낮은 선택성 | 조건에 맞는 행이 너무 많다면 전체 스캔이 더 적합할 수 있다. |
| 과도한 생성 | 사용할 가능성이 낮은 인덱스를 모든 컬럼에 추가하지 않는다. |
| 중복 인덱스 | PK, UNIQUE 등에서 이미 제공되는 키 검색 구조를 먼저 확인한다. |
| 컬럼에 함수 적용 | 일반 인덱스 키에 함수를 적용한 검색은 기존 인덱스를 그대로 활용하기 어려울 수 있다. |
| 출력 순서 | 인덱스가 있더라도 결과의 순서는 ORDER BY를 통해 명시해야 한다. |

일반적인 판단 순서:

1. 반복적으로 실행되는 쿼리의 WHERE, JOIN, ORDER BY 조건을 확인한다.
2. 검색 조건에 맞는 행의 비율과 해당 컬럼의 변경 빈도를 검토한다.
3. 기존 인덱스와 중복되는지 확인한다.
4. 인덱스 생성 전후 실행 계획을 비교한다.
5. 충분히 큰 실데이터와 대표 쿼리에서 읽기·쓰기 비용을 함께 검증한다.

복합 인덱스도 가능하다. 예를 들어 `(event_name, event_timestamp)` 순서의 인덱스는 이벤트 이름으로 찾은 뒤 시간 범위까지 제한하는 조회에 검토할 수 있다. 다만 이번 과제의 인덱스는 기존 단일 컬럼 인덱스만 유지한다.

---

## 3. 집계 함수(Aggregate Function)와 GROUP BY

### 3.1 정의

집계 함수는 여러 행의 값을 입력받아 하나의 요약된 결과값을 반환하는 함수이다. GROUP BY와 함께 사용하면 특정 기준으로 행들을 나누고 각 그룹에 대한 통계값을 만들 수 있다.

| 함수 | 기능 | 예시 |
| --- | --- | --- |
| COUNT(*) | 행의 수 | 전체 방문 세션 수 |
| COUNT(컬럼) | NULL이 아닌 값의 수 | 거래 ID가 존재하는 이벤트 수 |
| SUM(컬럼) | 값의 합계 | 판매 수량 및 상품 매출 |
| AVG(컬럼) | 값의 평균 | 상품 평균 가격 |
| MIN(컬럼) | 최솟값 | 가장 저렴한 가격 |
| MAX(컬럼) | 최댓값 | 가장 비싼 가격 |

SUM, AVG, MIN, MAX는 NULL 값을 무시한다. SUM은 합산할 NULL이 아닌 값이 없으면 NULL을 반환한다. AVG도 계산할 값이 없으면 NULL을 반환한다. COUNT(*)는 컬럼의 NULL 여부와 무관하게 행을 센다.

### 3.2 GROUP BY 없이 집계할 때

```sql
SELECT COUNT(*) AS total_sessions
FROM sessions;
```

현재 README의 샘플 데이터 기준 결과:

| total_sessions |
| ---: |
| 14 |

전체 세션이 하나의 집합으로 처리되어 결과는 한 행이다.

### 3.3 GROUP BY로 그룹을 만든 후 집계할 때

현재 프로젝트 Query 09:

```sql
SELECT source, COUNT(*) AS session_count
FROM sessions
GROUP BY source
ORDER BY session_count DESC, source ASC;
```

```mermaid
flowchart TD
    A["sessions: 전체 14행"] --> B["GROUP BY source"]
    B --> G["google: 4행"]
    B --> I["instagram: 3행"]
    B --> N["naver: 3행"]
    B --> D["(direct): 2행"]
    B --> K["kakao: 2행"]
    G --> C["COUNT(*) — 그룹별 1개 값"]
    I --> C
    N --> C
    D --> C
    K --> C
    C --> R["결과 5행"]
```

README에 정리된 샘플 데이터의 결과:

| source | session_count |
| --- | ---: |
| google | 4 |
| instagram | 3 |
| naver | 3 |
| (direct) | 2 |
| kakao | 2 |

#### 유입 경로별 방문 세션 수

| 유입 경로 | 세션 수 | 막대 그래프 |
| --- | ---: | --- |
| google | 4 | ████ |
| instagram | 3 | ███ |
| naver | 3 | ███ |
| (direct) | 2 | ██ |
| kakao | 2 | ██ |

막대 한 칸은 세션 1건을 의미한다. 이는 샘플 데이터 분포이며 실제 서비스의 유입 성과가 아니다.

### 3.4 SUM — 카테고리별 판매 수량과 상품 매출

현재 프로젝트 Query 10:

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

```mermaid
flowchart TD
    A["events + event_items + products"] --> B["JOIN: 이벤트와 상품 연결"]
    B --> C["WHERE: purchase 이벤트만 선택"]
    C --> D["GROUP BY: 상품 카테고리별 분류"]
    D --> E["SUM: 판매 수량과 수량 × 구매 단가 합산"]
    E --> F["ORDER BY: 상품 매출 내림차순 정렬"]
```

README에 정리된 샘플 결과:

| item_category | total_quantity | revenue(원) |
| --- | ---: | ---: |
| OUTER | 2 | 248,000 |
| BOTTOM | 2 | 118,000 |
| TOP | 3 | 107,000 |

| 카테고리 | 상품 매출(원) | 비교 그래프(약 1칸 = 2만 원) |
| --- | ---: | --- |
| OUTER | 248,000 | ████████████ |
| BOTTOM | 118,000 | ██████ |
| TOP | 107,000 | █████ |

주의할 점: 상품 매출은 `products.price` 대신 `event_items.item_price`를 사용했다. 현재 상품 가격이 변경되더라도 과거 이벤트 발생 당시의 단가를 보존하는 설계이기 때문이다. 이 지표는 샘플의 구매 상품 단가와 수량 합이며 환불, 세금, 배송비까지 반영한 실매출로 해석하지 않는다.

### 3.5 AVG — 카테고리별 평균 상품 가격

현재 프로젝트 Query 11:

```sql
SELECT item_category, AVG(price) AS avg_price
FROM products
GROUP BY item_category
ORDER BY avg_price DESC;
```

| item_category | avg_price(원) |
| --- | ---: |
| OUTER | 149,000 |
| BOTTOM | 69,000 |
| TOP | 40,500 |
| ACC | 30,000 |

예를 들어 어떤 카테고리의 가격이 30,000원, 40,000원, 50,000원이라면 AVG는 40,000원을 반환한다. 이 쿼리는 등록 상품의 평균 가격이며 구매 수량으로 가중한 평균 판매 단가는 아니다.

### 3.6 WHERE, GROUP BY, HAVING, ORDER BY의 차이

```mermaid
flowchart LR
    A["FROM / JOIN"] --> B["WHERE: 행 필터링"]
    B --> C["GROUP BY: 그룹 구성"]
    C --> D["집계 함수: 그룹별 계산"]
    D --> E["HAVING: 그룹 필터링"]
    E --> F["SELECT: 결과 컬럼"]
    F --> G["ORDER BY: 결과 정렬"]
```

위 순서는 개념적인 논리 처리 흐름이다. 실제 SQLite 내부 실행 방식은 최적화에 따라 달라질 수 있다.

```sql
SELECT source, COUNT(*) AS session_count
FROM sessions
GROUP BY source
HAVING COUNT(*) >= 3
ORDER BY session_count DESC, source ASC;
```

예상 결과: google(4), instagram(3), naver(3).

| 절 | 역할 |
| --- | --- |
| WHERE | 집계하기 전 개별 행을 필터링한다. |
| GROUP BY | 같은 기준값의 행을 그룹으로 묶는다. |
| HAVING | 집계 후 그룹 전체를 필터링한다. |
| SELECT | 반환할 값과 컬럼을 지정한다. |
| ORDER BY | 반환 결과의 순서를 지정한다. |

GROUP BY는 정렬을 보장하지 않는다. 원하는 출력 순서는 ORDER BY로 지정한다.

**캡처 권장:** Query 09와 Query 10 실행 결과. GROUP BY가 여러 행을 그룹별 한 행으로 요약하는 모습을 확인한다.

---

## 4. 도서 대출과 이력 관리

### 4.1 왜 대출 테이블을 별도로 만드는가?

회원과 도서의 정보만 보관하면 누가 언제 어떤 도서를 대출했고 언제 반납했는지 알기 어렵다.

회원은 여러 책을 대출할 수 있고, 한 도서도 서로 다른 시점에 여러 회원에게 대출될 수 있다. 따라서 대출 행위 자체를 `rentals`라는 독립된 테이블에 저장한다. 이를 통해 회원 중심의 이력과 도서 중심의 이력을 모두 조회할 수 있다.

```mermaid
erDiagram
    members ||..o{ rentals : "대출 회원"
    books ||..o{ rentals : "대출 도서"
    members {
        INTEGER member_id PK
        TEXT member_name
        INTEGER is_active
    }
    books {
        INTEGER book_id PK
        TEXT book_title
        INTEGER is_active
    }
    rentals {
        INTEGER rental_id PK
        INTEGER member_id FK
        INTEGER book_id FK
        TEXT borrowed_at
        TEXT due_date
        TEXT returned_at
    }
```

| 테이블 | 1행의 의미 | 역할 |
| --- | --- | --- |
| members | 회원 1명 | 회원의 기본 정보 |
| books | 도서 1개 | 도서의 기본 정보 |
| rentals | 대출 기록 1건 | 회원과 도서의 연결, 대출·반납 시점 관리 |

이 간단한 예제는 도서 ID 하나가 대출 가능한 도서 한 개를 의미한다고 가정한다. 같은 제목의 책이 여러 권 있다면 별도의 실물 도서 사본 테이블을 두는 설계도 검토할 수 있다.

### 4.2 대출 이력은 삭제하지 않는다

```mermaid
flowchart TD
    A["회원 1: 도서 1 대출"] --> B["INSERT rental_id 1"]
    B --> C["반납: returned_at UPDATE"]
    C --> D["대출 기록 1 유지"]
    D --> E["동일 도서를 다시 대출"]
    E --> F["INSERT rental_id 2"]
    F --> G["두 대출 기록 모두 조회 가능"]
```

| rental_id | member_id | book_id | borrowed_at | returned_at |
| ---: | ---: | ---: | --- | --- |
| 1 | 1 | 1 | 2026-12-01 | 2026-12-05 |
| 2 | 1 | 1 | 2026-12-10 | 2026-12-13 |
| 3 | 2 | 1 | 2026-12-31 | NULL |

- 반납은 기존 대출 기록을 삭제하는 것이 아니라 반납일을 UPDATE한다.
- 동일 회원이 같은 도서를 다시 대출하더라도 이전 기록을 덮어쓰지 않는다.
- 새로운 대출 행을 INSERT하여 각각의 대출을 고유하게 식별한다.
- 아직 반납되지 않은 대출은 `returned_at IS NULL`로 찾는다.

### 4.3 실습: 도서 대출 이력 DB

**기존 GA4 DB와 분리된 임시 DB를 사용한다.** 터미널에서 실행한다.

```bash
sqlite3 :memory:
```

SQLite 콘솔에서 아래 SQL을 순서대로 실행한다. `:memory:` DB는 연결을 종료하면 사라진다.

```sql
PRAGMA foreign_keys = ON;
.headers on
.mode column

CREATE TABLE members (
    member_id INTEGER PRIMARY KEY,
    member_name TEXT NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE books (
    book_id INTEGER PRIMARY KEY,
    book_title TEXT NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE rentals (
    rental_id INTEGER PRIMARY KEY,
    member_id INTEGER NOT NULL REFERENCES members(member_id) ON DELETE RESTRICT,
    book_id INTEGER NOT NULL REFERENCES books(book_id) ON DELETE RESTRICT,
    borrowed_at TEXT NOT NULL,
    due_date TEXT NOT NULL,
    returned_at TEXT
);

INSERT INTO members (member_id, member_name)
VALUES (1, '회원 A'), (2, '회원 B');

INSERT INTO books (book_id, book_title)
VALUES (1, 'SQL 입문');

-- 첫 번째 대출
INSERT INTO rentals VALUES
(1, 1, 1, '2026-12-01', '2026-12-08', NULL);

-- 반납해도 과거 대출 이력은 유지
UPDATE rentals
SET returned_at = '2026-12-05'
WHERE rental_id = 1;

-- 두 번째 대출 기록은 새로운 행으로 저장
INSERT INTO rentals VALUES
(2, 1, 1, '2026-12-10', '2026-12-17', '2026-12-13');

-- 다른 회원의 대출
INSERT INTO rentals VALUES
(3, 2, 1, '2026-12-31', '2027-01-07', NULL);
```

#### 회원별 대출 이력

```sql
SELECT r.rental_id, m.member_name, b.book_title,
       r.borrowed_at, r.returned_at
FROM rentals AS r
INNER JOIN members AS m ON r.member_id = m.member_id
INNER JOIN books AS b ON r.book_id = b.book_id
WHERE r.member_id = 1
ORDER BY r.borrowed_at;
```

예상 결과:

| rental_id | member_name | book_title | borrowed_at | returned_at |
| ---: | --- | --- | --- | --- |
| 1 | 회원 A | SQL 입문 | 2026-12-01 | 2026-12-05 |
| 2 | 회원 A | SQL 입문 | 2026-12-10 | 2026-12-13 |

#### 도서별 대출 이력

```sql
SELECT r.rental_id, m.member_name, b.book_title,
       r.borrowed_at, r.returned_at
FROM rentals AS r
INNER JOIN members AS m ON r.member_id = m.member_id
INNER JOIN books AS b ON r.book_id = b.book_id
WHERE r.book_id = 1
ORDER BY r.borrowed_at;
```

예상 결과:

| rental_id | member_name | book_title | borrowed_at | returned_at |
| ---: | --- | --- | --- | --- |
| 1 | 회원 A | SQL 입문 | 2026-12-01 | 2026-12-05 |
| 2 | 회원 A | SQL 입문 | 2026-12-10 | 2026-12-13 |
| 3 | 회원 B | SQL 입문 | 2026-12-31 | NULL |

### 4.4 회원이나 도서를 삭제하면 어떻게 되는가?

회원과 도서에 연결된 대출 이력이 존재할 때 부모 데이터를 삭제하면 참조 무결성과 이력 보존이 문제가 된다.

```sql
-- 의도적인 FK 오류 실습: 임시 DB에서만 실행
DELETE FROM members
WHERE member_id = 1;
```

예상 오류:

```text
FOREIGN KEY constraint failed
```

`ON DELETE RESTRICT`와 활성화된 FK 제약조건에 의해 이 회원을 참조하는 대출이 남아 있는 상태에서는 삭제할 수 없다.

| 처리 방법 | 결과 |
| --- | --- |
| 실제 DELETE | 자식 이력이 있으면 현재 예제에서는 FK 오류로 차단된다. |
| ON DELETE CASCADE | 부모 삭제 시 관련 대출 이력도 삭제될 수 있다. 이력 보존이 목표라면 적합하지 않을 수 있다. |
| 논리 삭제(Soft Delete) | is_active를 0으로 바꾸고 기존 행과 FK 연결을 유지한다. |

```sql
UPDATE members
SET is_active = 0
WHERE member_id = 1;

-- 현재 활성 회원만 조회
SELECT *
FROM members
WHERE is_active = 1;
```

논리 삭제는 행을 유지하는 방식이지 개인정보의 영구 보관을 정당화하는 것은 아니다. 실제 서비스에서는 보존 목적, 보존 기간과 삭제 정책에 따라 이력의 익명화 등도 별도로 설계해야 한다.

### 4.5 갱신 이력도 따로 관리해야 하는 경우

대출 기록을 유지하는 것과 변경 이력 전체를 유지하는 것은 다르다.

예를 들어 대출 기한을 7일 연장하면서 due_date를 UPDATE하면 현재 반납 예정일은 알 수 있지만 변경 전의 날짜는 자동으로 남지 않는다. 누가 언제 어떤 값으로 변경했는지 필요하다면 별도의 이력 테이블에 이전 값, 새 값, 변경 시각 등을 기록할 수 있다.

현재 GA4 프로젝트에서도 비슷한 원리가 사용된다.

| 정보 | 보관 위치 | 의미 |
| --- | --- | --- |
| 상품의 현재 가격 | products.price | 변경될 수 있는 상품 정보 |
| 이벤트 당시 상품 단가 | event_items.item_price | 과거 이벤트 당시의 단가 |
| 방문 이력 | sessions | 사용자별 각 방문 시점 |
| 행동 이력 | events | 세션 안에서 발생한 개별 행동 |

따라서 현재 가격을 UPDATE하더라도 과거 구매 이벤트의 단가가 의도하지 않게 바뀌지 않도록 구분한다. 단, 모든 과거 정보가 자동으로 보존되는 것은 아니며 필요한 값을 모델링 단계에서 결정해야 한다.

**캡처 권장:** 회원별 이력, 도서별 이력, FK로 삭제가 차단되는 결과.

---

## 5. 식별 관계와 비식별 관계 — GA4 ERD 수정

### 5.1 식별 관계(Identifying Relationship)

부모의 PK가 자식 테이블의 **PK 구성에 포함되는 관계**이다.

예: 주문 상세 번호가 주문 안에서만 유일한 구조.

```mermaid
erDiagram
    orders ||--o{ order_lines : "식별 관계"
    orders {
        INTEGER order_id PK
    }
    order_lines {
        INTEGER order_id PK,FK
        INTEGER line_no PK
        INTEGER quantity
    }
```

`order_lines`는 `(order_id, line_no)`를 복합 기본키로 사용한다. 부모의 주문 ID를 알아야 자식의 행을 식별할 수 있다.

| order_id(PK, FK) | line_no(PK) | quantity |
| ---: | ---: | ---: |
| 1 | 1 | 2 |
| 1 | 2 | 1 |
| 2 | 1 | 3 |

line_no 1만으로는 행을 찾을 수 없고 order_id도 필요하다. Mermaid ERD에서는 식별 관계를 **실선**(`--`)으로 표현한다.

### 5.2 비식별 관계(Non-identifying Relationship)

부모의 PK를 자식 테이블에서 FK로 참조하지만, 그 FK는 자식의 PK 구성에 포함되지 않는 관계이다.

```mermaid
erDiagram
    users ||..o{ sessions : "비식별 관계"
    users {
        INTEGER user_id PK
    }
    sessions {
        INTEGER session_id PK
        INTEGER user_id FK
    }
```

`sessions`의 PK는 session_id이다. user_id는 관계를 연결하는 FK일 뿐 세션의 PK를 구성하지 않는다.

| session_id(PK) | user_id(FK) |
| ---: | ---: |
| 1 | 1 |
| 13 | 1 |
| 2 | 2 |

session_id 하나만 알아도 해당 행을 고유하게 식별할 수 있다. Mermaid ERD에서는 비식별 관계를 **점선**(`..`)으로 표현한다.

### 5.3 두 관계의 비교

| 비교 항목 | 식별 관계 | 비식별 관계 |
| --- | --- | --- |
| 부모 PK의 사용 | 자식의 PK에 포함 | 자식의 일반 FK로 사용 |
| 자식 PK | 부모 키를 사용하여 구성 | 부모 키와 별도의 PK |
| ERD 연결선 | 실선 | 점선 |
| 예시 | 주문과 복합 PK 주문 상세 | 사용자와 세션 |

**주의:** 비식별 관계라고 해서 자식 데이터가 부모 없이 존재해도 된다는 의미는 아니다. FK가 NOT NULL이고 실제 FK 제약조건이 적용된다면 부모는 반드시 존재해야 한다. 식별 여부는 PK 구성 여부로 판단하며, 필수·선택 참여 여부와는 별개의 개념이다.

### 5.4 기존 GA4 ERD 관계 검토

기존 README는 네 개 관계를 실선으로 표현했다. 그러나 현재 스키마에서는 자식 테이블마다 독립적인 PK가 존재하므로 네 관계 모두 비식별 관계가 맞다.

| 부모 | 자식 | 자식 PK | 자식 FK | 관계 종류 |
| --- | --- | --- | --- | --- |
| users | sessions | session_id | user_id | 비식별 |
| sessions | events | event_id | session_id | 비식별 |
| events | event_items | event_item_id | event_id | 비식별 |
| products | event_items | event_item_id | product_id | 비식별 |

sessions의 `(user_id, ga_session_id)` 복합 UNIQUE 제약조건은 중복 세션을 방지한다. user_id가 복합 UNIQUE에 포함되어 있더라도 자식의 **PK**에 포함되지 않으므로 식별 관계로 바뀌지 않는다.

### 5.5 수정된 전체 GA4 ERD

다음 Mermaid ERD를 기존 README의 ERD 블록에 교체하여 사용할 수 있다.

```mermaid
erDiagram
    users ||..o{ sessions : "user_id"
    sessions ||..o{ events : "session_id"
    events ||..o{ event_items : "event_id"
    products ||..o{ event_items : "product_id"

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

| 기호 | 의미 |
| --- | --- |
| `PK` | 기본키 |
| `FK` | 외래키 |
| `UK` | UNIQUE 키 |
| `||` | 자식 한 행은 정확히 하나의 부모 행을 참조 |
| `o{` | 부모 한 행에는 0개 이상의 자식 행이 연결 가능 |
| `--` | 식별 관계(실선) |
| `..` | 비식별 관계(점선) |

현재 설계의 네 FK는 NOT NULL이라는 README 설명을 기준으로 표현하였다. 실제 카디널리티와 제약조건은 스키마에서 FK, NOT NULL, UNIQUE 등을 함께 확인해야 한다.

### 5.6 실제 DB에서 관계 검증

기존 GA4 DB에 접속한 상태에서 실행한다.

```sql
PRAGMA table_info(sessions);
PRAGMA foreign_key_list(sessions);

PRAGMA table_info(events);
PRAGMA foreign_key_list(events);

PRAGMA table_info(event_items);
PRAGMA foreign_key_list(event_items);
```

`table_info` 결과의 pk 값이 0보다 큰 컬럼이 PK 구성 컬럼이다. `foreign_key_list` 결과와 비교하여 FK가 PK에 들어있는지 확인한다.

**캡처 권장:** 수정 ERD가 점선으로 표시되는 화면과 PRAGMA 결과.

---

## 6. AUTOINCREMENT — 삭제 및 갱신 이슈

### 6.1 정의

AUTOINCREMENT는 SQLite에서 새로운 행을 삽입할 때 자동 생성되는 INTEGER PRIMARY KEY의 값이 과거 INSERT에서 사용되어 커밋된 rowid가 자동으로 재사용되지 않도록 관리하는 옵션이다. 행 식별자로 사용하는 정수값을 자동으로 배정할 수 있게 한다.

SQLite에서는 다음 두 문법을 구분해야 한다.

```sql
-- 기본 INTEGER PRIMARY KEY만 사용
CREATE TABLE plain_ids (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL
);

-- 자동 증가 알고리즘을 명시적으로 변경
CREATE TABLE auto_ids (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL
);
```

기본적인 SQLite rowid 테이블에서 `INTEGER PRIMARY KEY`도 ID를 생략하면 자동으로 값을 배정한다. AUTOINCREMENT는 단순히 자동 배정 기능이 있고 없고의 차이가 아니다.

SQLite 문법은 공백 없이 `AUTOINCREMENT`이다. MySQL의 `AUTO_INCREMENT` 문법과 다르다.

### 6.2 삭제 이슈: 삭제된 ID를 재사용하는가?

```mermaid
flowchart TD
    A["기존 ID: 1, 2, 3"] --> B["가장 큰 ID 3 삭제"]
    B --> C["INTEGER PRIMARY KEY"]
    B --> D["INTEGER PRIMARY KEY AUTOINCREMENT"]
    C --> E["현재 최대 ID 2"]
    D --> F["과거 INSERT의 최대 ID 3 기억"]
    E --> G["새 행: 자동 ID 3"]
    F --> H["새 행: 자동 ID 4"]
    style G fill:#fce8d5,stroke:#b45309,color:#452b17
    style H fill:#dbeafe,stroke:#2563eb,color:#173b77
```

| 시점 | 기본 INTEGER PRIMARY KEY | AUTOINCREMENT |
| --- | --- | --- |
| 최초 삽입 | 1, 2, 3 | 1, 2, 3 |
| ID 3 삭제 | 1, 2 | 1, 2 |
| 새 행 자동 삽입 | 1, 2, 3 | 1, 2, 4 |

기본 알고리즘은 일반적인 상황에서 현재 최대 rowid보다 1 큰 값을 배정하기 때문에 가장 큰 ID를 삭제하면 그 값을 다시 사용할 수 있다. 중간 ID를 삭제했다고 반드시 빈 번호부터 채우는 것은 아니다.

AUTOINCREMENT는 이전에 커밋된 INSERT에서 사용된 최대 rowid의 기록을 참조한다. 자동 배정을 통해 이전에 커밋된 INSERT의 ID가 재사용되는 것을 방지한다. 롤백된 트랜잭션의 ID는 이 보장에 포함되지 않으며, 명시적으로 지정하거나 UPDATE한 ID까지 모든 방식으로 막는 기능은 아니다.

### 6.3 실습: 삭제 후 자동 ID 비교

새 터미널 또는 기존 SQLite 콘솔을 종료한 후 다음처럼 별도 임시 DB에서 진행한다.

```bash
sqlite3 :memory:
```

```sql
.headers on
.mode column

CREATE TABLE plain_ids (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL
);

CREATE TABLE auto_ids (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL
);

INSERT INTO plain_ids (name) VALUES ('A'), ('B'), ('C');
INSERT INTO auto_ids (name) VALUES ('A'), ('B'), ('C');

DELETE FROM plain_ids WHERE id = 3;
DELETE FROM auto_ids WHERE id = 3;

INSERT INTO plain_ids (name) VALUES ('D');
INSERT INTO auto_ids (name) VALUES ('D');

SELECT * FROM plain_ids ORDER BY id;
SELECT * FROM auto_ids ORDER BY id;

SELECT name, seq
FROM sqlite_sequence
WHERE name = 'auto_ids';
```

예상 결과:

| plain_ids.id | name | auto_ids.id | name |
| ---: | --- | ---: | --- |
| 1 | A | 1 | A |
| 2 | B | 2 | B |
| 3 | D | 4 | D |

| name | seq |
| --- | ---: |
| auto_ids | 4 |

`sqlite_sequence`는 AUTOINCREMENT를 사용하는 테이블의 자동 키 관리를 위한 SQLite 내부 테이블이다. 일반적인 사용에서는 이 테이블의 값을 직접 수정하거나 삭제하지 않는다.

### 6.4 갱신 이슈: UPDATE와 자동 증가

```sql
-- 위 임시 DB에 이어 실행
UPDATE auto_ids
SET name = 'D 수정'
WHERE id = 4;

SELECT *
FROM auto_ids
ORDER BY id;
```

결과에서 이름은 변경되지만 ID 4는 그대로 유지된다.

| id | name |
| ---: | --- |
| 1 | A |
| 2 | B |
| 4 | D 수정 |

AUTOINCREMENT는 UPDATE 때마다 번호를 증가시키는 기능이 아니다. 새로운 행의 자동 ID 배정에 관한 기능이다.

PK를 직접 변경하는 SQL은 제약조건이 허용하는 경우 실행될 수 있지만, 다른 테이블의 FK가 그 PK를 참조하면 연결 관계에 영향을 줄 수 있다. 부모 PK를 변경할 때 현재 GA4 도메인의 FK 제약조건과 ON UPDATE 정책을 확인해야 하며, 일반적으로 식별자를 불필요하게 변경하지 않는다.

또한 `sqlite_sequence`의 관리 기록은 INSERT 중심이며 rowid를 UPDATE하여 변경하는 동작 자체는 기록하지 않는다. 그래서 이 기록을 모든 종류의 변경을 추적하는 감사 이력으로 사용하면 안 된다.

### 6.5 삭제와 갱신 시 SQLite 내부에서 일어나는 일

```mermaid
flowchart TD
    A["SQL 실행"] --> B["INSERT"]
    A --> C["DELETE"]
    A --> D["UPDATE"]
    B --> E["새 행 및 자동 ID 배정"]
    E --> J["AUTOINCREMENT 관리 정보 필요 시 갱신"]
    C --> F["기존 행 제거"]
    F --> K["AUTOINCREMENT의 과거 최대 기록은 일반 삭제로 초기화되지 않음"]
    D --> G["지정된 컬럼 값 변경"]
    G --> L["일반 컬럼 변경은 ID 유지"]
```

### 6.6 주의사항

- ID는 데이터 식별자이지 결과 행 번호 또는 현재 데이터 개수가 아니다.
- 삭제되거나 실패한 INSERT 등의 영향으로 번호 사이에 공백이 생길 수 있다.
- AUTOINCREMENT가 연속된 번호를 반드시 보장하지는 않는다.
- 추가 관리 과정 때문에 INSERT에 비용이 더 발생할 수 있다.
- 기존 이력을 참조하는 FK가 있는 경우 PK 재사용·변경의 영향을 검토한다.
- 테이블의 DELETE만으로 AUTOINCREMENT의 번호가 자동으로 1부터 시작하지 않는다.
- AUTOINCREMENT만으로 데이터 이력을 보존하지는 못한다. 대출 기록과 이벤트처럼 이력 보존에 필요한 행 자체를 유지해야 한다.

현재 GA4 프로젝트에서는 README와 실제 스키마의 PK 선언을 확인한다. 이 설명을 실습하기 위해 기존 테이블의 PK를 ALTER하거나 초기화할 필요는 없다.

**캡처 권장:** 일반 PK와 AUTOINCREMENT 테이블의 ID 비교 결과 및 sqlite_sequence 결과.

---

## 7. SQLite 날짜(Date) 연산 처리 과정

### 7.1 SQLite의 날짜 저장 방식

SQLite에는 별도의 날짜·시간 전용 저장 클래스가 없다. 날짜와 시간을 대표적으로 다음 형태로 저장한다.

| 저장 형식 | 예시 | 설명 |
| --- | --- | --- |
| TEXT | 2026-12-31 10:00:00 | ISO 형식의 날짜·시간 문자열 |
| INTEGER | Unix epoch 초 | UTC 기준 1970-01-01 00:00:00 이후 초 단위 |
| REAL | Julian day number | 율리우스일 기준의 일수 값 |

현재 GA4 프로젝트는 날짜·시간을 TEXT 형식으로 저장하며 README에서는 KST 기준으로 가정한다.

`first_seen_at`, `session_start_at`, `event_timestamp` 등이 이에 해당한다.

### 7.2 날짜를 문자열로 저장해도 날짜 연산이 가능한 이유

SQLite의 날짜 함수는 지원하는 날짜·시간 입력 형식을 해석하고, 날짜 계산에 필요한 내부 표현을 이용해 수정자(modifier)를 적용한 뒤 요청한 반환 형식으로 출력한다.

예:

```sql
SELECT date('2026-12-31', '+7 days') AS due_date;
```

```mermaid
flowchart TD
    A["입력 TEXT: 2026-12-31"] --> B["SQLite가 지원 날짜 형식으로 해석"]
    B --> C["날짜 계산용 내부 표현"]
    C --> D["modifier: +7 days 적용"]
    D --> E["연도 및 월 경계 반영"]
    E --> F["date 반환 형식: YYYY-MM-DD"]
    F --> G["결과 TEXT: 2027-01-07"]
```

DATE 함수는 단순히 문자열의 마지막 숫자에 7을 더하지 않는다. 달력의 월과 연도 경계를 반영해 다음 날짜를 계산한다. 위 그래프는 내부 구현을 이해하기 위한 개념적인 처리 흐름이다.

### 7.3 대표 날짜 함수

| 함수 | 반환 형식 | 주요 목적 |
| --- | --- | --- |
| date() | TEXT: YYYY-MM-DD | 날짜 추출 또는 계산 |
| time() | TEXT: HH:MM:SS | 시간 추출 또는 계산 |
| datetime() | TEXT: YYYY-MM-DD HH:MM:SS | 날짜와 시간 동시 계산 |
| julianday() | REAL | 일수 차이 등 날짜 간격 계산 |
| unixepoch() | 기본 INTEGER | Unix epoch 초 단위 계산 |
| strftime() | TEXT | 원하는 형식으로 날짜·시간 출력 |

`unixepoch()` 등은 사용하는 SQLite 버전에 따라 지원 여부와 옵션이 달라질 수 있다. 이 문서의 핵심 날짜 실습은 date, datetime, julianday, strftime을 사용한다.

### 7.4 날짜 더하기, 빼기, 시간 연산

SQLite 콘솔에서 실행한다. 고정된 날짜를 사용하여 언제 실행해도 동일한 결과를 얻을 수 있도록 했다.

```sql
SELECT date('2026-12-31', '+7 days') AS due_date;

SELECT date('2026-12-31', '-7 days') AS previous_date;

SELECT datetime('2026-12-31 10:00:00', '+2 hours') AS later_time;

SELECT strftime('%Y-%m', '2026-12-31 10:00:00') AS year_month;
```

| 연산 | 결과 |
| --- | --- |
| 7일 더하기 | 2027-01-07 |
| 7일 빼기 | 2026-12-24 |
| 2시간 더하기 | 2026-12-31 12:00:00 |
| 연월 추출 | 2026-12 |

시간까지 필요한 연산에서 `date()`를 사용하면 결과에 시간 부분이 표시되지 않는다. 날짜와 시간을 모두 보존하려면 `datetime()`을 사용한다.

### 7.5 수정자(modifier)의 적용 순서

SQLite 날짜 함수에 여러 수정자를 입력하면 왼쪽에서 오른쪽 순서대로 적용된다.

```sql
SELECT date('2026-12-15', 'start of month', '+7 days') AS result_a,
       date('2026-12-15', '+7 days', 'start of month') AS result_b;
```

```mermaid
flowchart TD
    A["2026-12-15"] --> B["start of month"]
    A --> C["+7 days"]
    B --> D["2026-12-01"]
    C --> E["2026-12-22"]
    D --> F["+7 days"]
    E --> G["start of month"]
    F --> H["2026-12-08"]
    G --> I["2026-12-01"]
```

| 적용 순서 | 결과 |
| --- | --- |
| 월초 이동 → 7일 더하기 | 2026-12-08 |
| 7일 더하기 → 월초 이동 | 2026-12-01 |

달력의 월별 일수가 다르므로 한 달 더하기와 30일 더하기는 항상 같지 않다. 월말이나 윤년 날짜에 월·연도 단위 연산이 필요할 때에는 목표 날짜의 정책과 사용하는 SQLite 버전의 수정자 처리 규칙을 확인한다.

### 7.6 두 날짜 사이의 일수 계산

```sql
SELECT julianday('2027-01-07') - julianday('2026-12-31')
       AS elapsed_days;
```

결과: 7.0일.

```mermaid
flowchart LR
    A["시작일: 2026-12-31"] --> B["julianday로 수치화"]
    C["종료일: 2027-01-07"] --> D["julianday로 수치화"]
    B --> E["종료일 수치 - 시작일 수치"]
    D --> E
    E --> F["경과 일수: 7.0"]
```

날짜 문자열을 그대로 빼는 연산은 의도한 날짜 차이를 구하는 방법이 아니다. 날짜 함수로 변환하여 연산한다. 시간까지 존재하면 결과가 소수 일수가 될 수 있다. 예를 들어 12시간은 0.5일이다.

### 7.7 도서 대출 연체 일수 계산

4장에서 생성한 대출 임시 DB가 열려 있는 상태에서 실행한다. 종료했다면 4장의 실습을 다시 실행한 후 조회한다.

```sql
SELECT rental_id,
       due_date,
       '2027-01-10' AS check_date,
       julianday('2027-01-10') - julianday(due_date) AS overdue_days
FROM rentals
WHERE returned_at IS NULL
  AND due_date < '2027-01-10'
ORDER BY overdue_days DESC;
```

예상 결과:

| rental_id | due_date | check_date | overdue_days |
| ---: | --- | --- | ---: |
| 3 | 2027-01-07 | 2027-01-10 | 3.0 |

```mermaid
flowchart LR
    A["대출일: 12/31"] -->|"7일"| B["반납 예정일: 1/7"]
    B -->|"3일 경과"| C["확인일: 1/10"]
    C --> D["연체 3일"]
```

`returned_at IS NULL` 조건을 적용하여 이미 반납한 도서는 제외한다. 정책상 반납 예정일 당일에는 연체가 아니라고 가정한다.

### 7.8 GA4 이벤트의 날짜 분석

기존 프로젝트 데이터베이스에서 실행할 수 있다.

```sql
SELECT date(event_timestamp) AS event_date,
       COUNT(*) AS event_count
FROM events
GROUP BY date(event_timestamp)
ORDER BY event_date;
```

처리 과정: 이벤트 시간에서 날짜 부분을 추출하고, 날짜별로 그룹을 만든 뒤 이벤트 수를 계산한다.

하루 동안 발생한 이벤트를 찾을 때는 다음 범위 조건도 사용할 수 있다.

```sql
SELECT *
FROM events
WHERE event_timestamp >= '2026-12-01 00:00:00'
  AND event_timestamp <  '2026-12-02 00:00:00'
ORDER BY event_timestamp;
```

동일한 시간대와 고정된 ISO 형식의 TEXT라면 위와 같은 날짜·시간 문자열 비교를 사용할 수 있다. 향후 event_timestamp에 일반 인덱스를 만들 경우 직접 범위를 지정하는 조건이 `date(event_timestamp)`로 컬럼을 감싼 조건보다 그 인덱스를 활용하기 쉬울 수 있다.

```sql
-- 날짜 함수를 적용하는 조회
SELECT *
FROM events
WHERE date(event_timestamp) = '2026-12-01';
```

두 형태는 현재 샘플의 저장 형식이 일관적일 때 동일한 날의 행을 찾는 데 사용할 수 있다. 실제 인덱스 적용 여부는 실행 계획으로 확인한다.

### 7.9 시간대 주의사항

```sql
SELECT datetime('now') AS utc_now,
       datetime('now', 'localtime') AS system_local_now;
```

SQLite의 `now`는 UTC 기준이다. localtime은 SQLite가 실행되는 환경의 시스템 시간대에 따라 달라지므로 무조건 KST라고 가정하면 안 된다. 원본 프로젝트의 시간대 표기와 데이터 저장 기준을 일치시켜야 한다.

실서비스에서는 UTC 또는 일관적인 시간대 기준으로 저장하고, 보고서와 화면에서 요구되는 시간대로 변환하는 방식을 검토할 수 있다. 현재 예제는 KST 기준으로 작성된 가상 날짜·시간 문자열을 그대로 해석하는 학습용 분석이다.

**캡처 권장:** 날짜 더하기, 수정자 순서 비교, julianday 차이와 연체일 계산 결과.

---

## 8. 핵심 개념 요약 및 실습 체크리스트

| 개념 | 한 문장 답변 |
| --- | --- |
| 풀 스캔 | 조건에 맞는 데이터를 찾기 위해 테이블의 행 전체를 탐색하는 방식이다. |
| 인덱스 | 검색할 키와 원본 행 식별 정보를 보관하여 필요한 행에 효율적으로 접근하는 별도 구조이다. |
| 인덱스 주의사항 | 자주 조회하는 컬럼을 우선 검토하되 선택성과 저장 공간, INSERT·UPDATE·DELETE 비용을 함께 고려해야 한다. |
| 집계 함수 | 여러 행의 값을 하나의 요약 통계값으로 반환하는 함수이다. |
| GROUP BY | 같은 기준값의 행을 그룹으로 묶어 그룹별 집계를 가능하게 한다. |
| 이력 관리 | 과거 행위의 기록을 유지하여 회원이나 도서 등 다양한 기준으로 재조회할 수 있게 한다. |
| 식별 관계 | 부모 PK가 자식 PK의 구성 요소가 되는 관계로 ERD에서 실선으로 표시한다. |
| 비식별 관계 | 부모 PK가 자식의 FK로 참조되지만 자식 PK에 포함되지 않는 관계로 ERD에서 점선으로 표시한다. |
| AUTOINCREMENT | SQLite에서 자동 생성되는 정수 기본키의 과거 커밋된 INSERT ID 재사용을 방지하는 옵션이다. |
| 날짜 연산 | 날짜 함수가 입력을 해석하고 수정자를 순서대로 적용하거나 수치화하여 날짜 차이를 계산한다. |

### 추가 실습 체크리스트

- [ ] events의 인덱스 미사용 조회에서 SCAN 실행 계획 확인
- [ ] events의 인덱스 사용 조회에서 SEARCH 실행 계획 확인
- [ ] 인덱스가 별도 객체이며 원본 테이블에 컬럼을 추가하지 않는다는 점 확인
- [ ] Query 09, 10, 11의 GROUP BY / COUNT / SUM / AVG 결과 확인
- [ ] 도서 대출 임시 DB에서 회원별·도서별 이력 비교
- [ ] FK 참조가 있는 회원의 실제 삭제 차단 확인
- [ ] 전체 GA4 ERD의 네 관계를 비식별 점선으로 수정
- [ ] 일반 INTEGER PRIMARY KEY와 AUTOINCREMENT의 삭제 후 키 배정 비교
- [ ] 일반 UPDATE 후 기존 ID가 유지되는지 확인
- [ ] 날짜 연산과 날짜 수정자 순서 비교
- [ ] julianday를 사용한 도서 연체 일수 계산

### 실습 캡처 파일명 추천

별도의 추가 학습 증빙이 필요하다면 아래처럼 정리할 수 있다. 기존 과제의 필수 결과 15개를 대체하는 것이 아니라 보충하기 위한 자료이다.

```text
results/
└── additional_study/
    ├── 01_full_scan.png
    ├── 02_index_search.png
    ├── 03_group_by.png
    ├── 04_rental_history.png
    ├── 05_fk_delete_error.png
    ├── 06_non_identifying_erd.png
    ├── 07_autoincrement.png
    └── 08_date_operations.png
```

도서 대출과 자동 증가 예제는 임시 DB에서 실습했으므로 기존 GA4 프로젝트의 데이터와 섞이지 않는다. 인덱스 확인과 조회용 예제는 기존 GA4 DB에서 실행할 수 있다.

---

## 9. 참고 자료

SQLite 전용 문법과 동작을 확인할 수 있는 공식 문서 및 ERD 표기법:

- [SQLite — Query Planning](https://www.sqlite.org/queryplanner.html): 테이블 탐색, 인덱스 및 쿼리 플래너
- [SQLite — EXPLAIN QUERY PLAN](https://www.sqlite.org/eqp.html): SCAN, SEARCH 등 실행 계획
- [SQLite — CREATE INDEX](https://www.sqlite.org/lang_createindex.html): 인덱스 생성 문법
- [SQLite — Built-in Aggregate Functions](https://www.sqlite.org/lang_aggfunc.html): COUNT, SUM, AVG와 NULL 처리
- [SQLite — Foreign Key Support](https://www.sqlite.org/foreignkeys.html): 외래키, 삭제 및 갱신 정책
- [SQLite — AUTOINCREMENT](https://www.sqlite.org/autoinc.html): 자동 rowid 배정, 재사용, sqlite_sequence
- [SQLite — Date And Time Functions](https://www.sqlite.org/lang_datefunc.html): 날짜·시간 함수, 수정자와 반환 형식
- [Mermaid — Entity Relationship Diagrams](https://mermaid.js.org/syntax/entityRelationshipDiagram.html): ERD의 카디널리티 및 식별·비식별 연결선

> 기존 GA4 프로젝트 README.md와 queries.sql의 테이블 구조 및 샘플 결과를 예시로 활용하였다. 도서 대출과 키 자동 증가 예제는 추가 개념 학습을 위해 별도로 구성하였다. 조회 결과와 실행 계획은 각 실행 환경의 데이터와 SQLite 버전에 따라 확인해야 한다.
