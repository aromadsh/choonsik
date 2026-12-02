"""과제의 직접 구현 정렬 알고리즘과 보너스 DIFF·성능 비교 기능."""
from pathlib import Path
import time

def merge_sort(items, key=lambda x: x):
    """안정 병합 정렬: 평균·최악 O(n log n), 추가 메모리 O(n)."""
    items = list(items)
    if len(items) < 2:
        return items
    middle = len(items) // 2
    left, right = merge_sort(items[:middle], key), merge_sort(items[middle:], key)
    result, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        if key(left[i]) <= key(right[j]):
            result.append(left[i]); i += 1
        else:
            result.append(right[j]); j += 1
    return result + left[i:] + right[j:]

def insertion_sort(items, key=lambda x: x):
    """안정 삽입 정렬: 최선 O(n), 평균·최악 O(n²)."""
    items = list(items)
    for i in range(1, len(items)):
        item, j = items[i], i - 1
        while j >= 0 and key(items[j]) > key(item):
            items[j + 1] = items[j]
            j -= 1
        items[j + 1] = item
    return items

def diff_lines(before, after):
    """최장 공통 부분 수열(LCS)을 이용한 줄 단위 비교: 시간·공간 O(N*M). 파일 이력은 추적하지 않습니다."""
    a = Path(before).read_text(encoding='utf-8').splitlines()
    b = Path(after).read_text(encoding='utf-8').splitlines()
    n, m = len(a), len(b)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            dp[i][j] = 1 + dp[i + 1][j + 1] if a[i] == b[j] else max(dp[i + 1][j], dp[i][j + 1])
    i = j = 0
    result = []
    while i < n and j < m:
        if a[i] == b[j]:
            result.append('  ' + a[i]); i += 1; j += 1
        elif dp[i + 1][j] >= dp[i][j + 1]:
            result.append('- ' + a[i]); i += 1
        else:
            result.append('+ ' + b[j]); j += 1
    while i < n:
        result.append('- ' + a[i]); i += 1
    while j < m:
        result.append('+ ' + b[j]); j += 1
    return result

def benchmark():
    """같은 역순 데이터를 대상으로 파일 입출력을 제외한 메모리 정렬 시간을 비교합니다."""
    print('N | Merge(ms) | Insertion(ms) | Equal')
    for n in (100, 500, 1000, 2000):
        data = list(range(n, 0, -1))
        start = time.perf_counter(); a = merge_sort(data)
        merge_ms = (time.perf_counter() - start) * 1000
        start = time.perf_counter(); b = insertion_sort(data)
        insertion_ms = (time.perf_counter() - start) * 1000
        print(f'{n} | {merge_ms:.3f} | {insertion_ms:.3f} | {a == b}')
