"""
File: clause_encoders.py — Lớp ClauseEncoders (Stateless @staticmethod)

Nhiệm vụ:
- @staticmethod def encode_fact(var: int, is_criminal: bool) -> List[List[int]]:
    Trả về [[var]] hoặc [[-var]].

- @staticmethod def encode_same(var1: int, var2: int) -> List[List[int]]:
    Trả về [[-var1, var2], [var1, -var2]].

- @staticmethod def encode_different(var1: int, var2: int) -> List[List[int]]:
    Trả về [[-var1, -var2], [var1, var2]].

- @staticmethod def encode_at_most(lits: List[int], k: int) -> List[List[int]]:
    Áp dụng đúng quy tắc biên ở Mục 2.2:
    + k < 0 -> trả về [[]] (UNSAT).
    + k >= m -> trả về [] (Tautology).
    + k == 0 (với m > 0) -> trả về [[-x] for x in lits].
    + 0 < k < m -> sinh C(m, k+1) mệnh đề [-x for x in comb] với comb in combinations(lits, k+1).

- @staticmethod def encode_at_least(lits: List[int], k: int) -> List[List[int]]:
    Áp dụng đúng quy tắc biên ở Mục 2.2:
    + k <= 0 -> trả về [] (Tautology).
    + k > m -> trả về [[]] (UNSAT).
    + k == m (với m > 0) -> trả về [[x] for x in lits].
    + 0 < k < m -> sinh C(m, m-k+1) mệnh đề [x for x in comb] với comb in combinations(lits, m-k+1).

- @staticmethod def encode_exactly(lits: List[int], k: int) -> List[List[int]]:
    Nối kết quả của encode_at_least(lits, k) và encode_at_most(lits, k).

- @staticmethod def encode_parity(region_vars: List[int], parity_val: int) -> List[List[int]]:
    Với mọi c in {0, ..., |R|} mà (c mod 2) != parity_val, sinh mệnh đề chặn cho từng tổ hợp con
    kích thước c của region_vars (literal âm cho phần tử thuộc tổ hợp, literal dương cho phần tử ngoài tổ hợp).

- @staticmethod def encode_compare_region(vars_r1: List[int], vars_r2: List[int], compare_op: CompareOperator) -> List[List[int]]:
    Loại bỏ phần giao common = set(vars_r1) & set(vars_r2) khỏi hai danh sách để được r1_only và r2_only.
    Tạo combined_lits = [+v for v in r1_only] + [-u for u in r2_only] và đặt offset = len(r2_only).
    Quy về các hàm đếm trên combined_lits:
    + EQ -> encode_exactly(combined_lits, offset)
    + GT -> encode_at_least(combined_lits, offset + 1)
    + GE -> encode_at_least(combined_lits, offset)
    + LT -> encode_at_most(combined_lits, offset - 1)
    + LE -> encode_at_most(combined_lits, offset)
    + NE -> chặn mọi tổ hợp kích thước offset của combined_lits.
"""
