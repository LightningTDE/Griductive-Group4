# Cung cấp các hàm mã hóa ràng buộc logic của Griductive sang danh sách mệnh đề CNF.

from collections import Counter, deque
from collections.abc import Callable, Iterator
from itertools import combinations, product

from common.enums import CompareOperator
from common.exceptions import InvalidClueError

from .region_resolver import RegionResolver


class ClauseEncoders:
    # Tập hợp bộ mã hóa tĩnh chuyển các ràng buộc miền bài toán sang CNF `list[list[int]]`.

    @staticmethod
    def encode_fact(lit: int) -> list[list[int]]:
        """Mã hóa một sự kiện khẳng định thành mệnh đề đơn vị `[[lit]]`.

        Parameters
        ----------
        lit : int
            Literal nguyên khác 0 biểu diễn sự kiện bắt buộc đúng.

        Returns
        -------
        list[list[int]]
            Danh sách gồm một mệnh đề đơn vị.
        """
        return [[lit]]

    @staticmethod
    def encode_same(var1: int, var2: int) -> list[list[int]]:
        """Mã hóa quan hệ tương đương `var1 <-> var2` thành hai mệnh đề CNF.

        Parameters
        ----------
        var1 : int
            Chỉ số biến SAT thứ nhất.
        var2 : int
            Chỉ số biến SAT thứ hai.

        Returns
        -------
        list[list[int]]
            Danh sách hai mệnh đề `[[-var1, var2], [var1, -var2]]`.
        """
        return [[-var1, var2], [var1, -var2]]

    @staticmethod
    def encode_different(var1: int, var2: int) -> list[list[int]]:
        """Mã hóa quan hệ khác trạng thái `var1 XOR var2` thành hai mệnh đề CNF.

        Parameters
        ----------
        var1 : int
            Chỉ số biến SAT thứ nhất.
        var2 : int
            Chỉ số biến SAT thứ hai.

        Returns
        -------
        list[list[int]]
            Danh sách hai mệnh đề `[[-var1, -var2], [var1, var2]]`.
        """
        return [[-var1, -var2], [var1, var2]]

    @staticmethod
    def encode_at_most(lits: list[int], k: int) -> list[list[int]]:
        """Mã hóa ràng buộc lực lượng `sum(lits) <= k` kèm các trường hợp biên.

        Parameters
        ----------
        lits : list[int]
            Danh sách các literal cần giới hạn số lượng đúng.
        k : int
            Ngưỡng tối đa số literal được phép nhận giá trị đúng.

        Returns
        -------
        list[list[int]]
            Tập mệnh đề CNF tương đương (`[[]]` nếu `k < 0`, `[]` nếu `k >= len(lits)`).
        """
        if k < 0:
            return [[]]
        if k >= len(lits):
            return []
        return [[-lit for lit in group] for group in combinations(lits, k + 1)]

    @staticmethod
    def encode_at_least(lits: list[int], k: int) -> list[list[int]]:
        """Mã hóa ràng buộc lực lượng `sum(lits) >= k` kèm các trường hợp biên.

        Parameters
        ----------
        lits : list[int]
            Danh sách các literal cần bảo đảm số lượng đúng tối thiểu.
        k : int
            Ngưỡng tối thiểu số literal phải nhận giá trị đúng.

        Returns
        -------
        list[list[int]]
            Tập mệnh đề CNF tương đương (`[]` nếu `k <= 0`, `[[]]` nếu `k > len(lits)`).
        """
        return ClauseEncoders.encode_at_most([-lit for lit in lits], len(lits) - k)

    @staticmethod
    def encode_exactly(lits: list[int], k: int) -> list[list[int]]:
        """Mã hóa ràng buộc lực lượng `sum(lits) == k` bằng kết hợp `at_least` và `at_most`.

        Parameters
        ----------
        lits : list[int]
            Danh sách các literal tham gia đếm.
        k : int
            Số lượng chính xác literal phải nhận giá trị đúng.

        Returns
        -------
        list[list[int]]
            Tập mệnh đề CNF tương đương ràng buộc bằng đúng `k`.
        """
        return ClauseEncoders.encode_at_least(lits, k) + ClauseEncoders.encode_at_most(lits, k)

    @staticmethod
    def encode_parity(region_lits: list[int], parity_val: int) -> list[list[int]]:
        """Mã hóa ràng buộc chẵn hoặc lẻ số literal đúng trong một vùng.

        Parameters
        ----------
        region_lits : list[int]
            Danh sách literal ứng với các ô trong vùng.
        parity_val : int
            `0` yêu cầu tổng chẵn, `1` yêu cầu tổng lẻ.

        Returns
        -------
        list[list[int]]
            Tập mệnh đề CNF loại bỏ các phép gán sai tính chẵn/lẻ.
        """
        if parity_val not in (0, 1):
            raise InvalidClueError(f"Invalid parity: {parity_val!r}")

        return [
            [-lit if is_true else lit for lit, is_true in zip(region_lits, values)]
            for values in product((False, True), repeat=len(region_lits))
            if sum(values) % 2 != parity_val
        ]

    @staticmethod
    def encode_compare_region(
        lits_r1: list[int], lits_r2: list[int], compare_op: CompareOperator
    ) -> list[list[int]]:
        """Mã hóa phép so sánh số lượng literal đúng giữa hai vùng có thể giao nhau.

        Parameters
        ----------
        lits_r1 : list[int]
            Danh sách literal của vùng thứ nhất.
        lits_r2 : list[int]
            Danh sách literal của vùng thứ hai.
        compare_op : CompareOperator
            Toán tử so sánh (`==`, `!=`, `>`, `>=`, `<`, `<=`).

        Returns
        -------
        list[list[int]]
            Tập mệnh đề CNF biểu diễn quan hệ so sánh giữa hai vùng.
        """
        # So sánh L với R tương đương so sánh L + (|R| - R) với |R|.
        counts = Counter(lits_r1)
        counts.update(-lit for lit in lits_r2)
        target = len(lits_r2)
        lits = []
        for var in sorted({abs(lit) for lit in counts}):
            positive, negative = counts[var], counts[-var]
            # Một cặp x và ¬x luôn đóng góp đúng 1 vào tổng.
            target -= min(positive, negative)
            lits.extend([var] * max(positive - negative, 0))
            lits.extend([-var] * max(negative - positive, 0))

        match compare_op:
            case CompareOperator.EQ:
                return ClauseEncoders.encode_exactly(lits, target)
            case CompareOperator.NE:
                return ClauseEncoders._forbid_count(lits, target)
            case CompareOperator.GT:
                return ClauseEncoders.encode_at_least(lits, target + 1)
            case CompareOperator.GE:
                return ClauseEncoders.encode_at_least(lits, target)
            case CompareOperator.LT:
                return ClauseEncoders.encode_at_most(lits, target - 1)
            case CompareOperator.LE:
                return ClauseEncoders.encode_at_most(lits, target)
            case _:
                raise InvalidClueError(f"Invalid comparison operator: {compare_op!r}")

    @staticmethod
    def encode_both_neighbors(lits: list[int], cells: list[str]) -> list[list[int]]:
        """Mã hóa ràng buộc có đúng 2 ô thỏa thuộc tính và 2 ô đó kề nhau theo 8 hướng.

        Parameters
        ----------
        lits : list[int]
            Danh sách literal tương ứng từng ô trong `cells`.
        cells : list[str]
            Danh sách mã ô cùng thứ tự với `lits`.

        Returns
        -------
        list[list[int]]
            Tập mệnh đề CNF yêu cầu đúng 2 ô thỏa mãn và nằm kề nhau 8 hướng.
        """
        pairs = ClauseEncoders._pair_literals_with_cells(lits, cells)
        clauses = ClauseEncoders.encode_exactly(lits, 2)
        for (left_lit, left_cell), (right_lit, right_cell) in combinations(pairs, 2):
            if not RegionResolver.are_adjacent_8(left_cell, right_cell):
                clauses.append([-left_lit, -right_lit])
        return clauses

    @staticmethod
    def encode_connected(lits: list[int], cells: list[str]) -> list[list[int]]:
        """Mã hóa tính liên thông 4 hướng của tập ô thỏa thuộc tính trong vùng.

        Parameters
        ----------
        lits : list[int]
            Danh sách literal ứng với thuộc tính mục tiêu của từng ô.
        cells : list[str]
            Danh sách mã ô cùng thứ tự với `lits`.

        Returns
        -------
        list[list[int]]
            Tập mệnh đề CNF bảo đảm mọi ô thỏa thuộc tính tạo thành một thành phần liên thông cạnh.
        """
        ClauseEncoders._pair_literals_with_cells(lits, cells)
        neighbors: list[set[int]] = [set() for _ in cells]
        for left, right in combinations(range(len(cells)), 2):
            if RegionResolver.are_adjacent_4(cells[left], cells[right]):
                neighbors[left].add(right)
                neighbors[right].add(left)

        clauses = []
        for separator in ClauseEncoders._minimal_separators(neighbors):
            crossing = [lits[index] for index in sorted(separator)]
            components = list(ClauseEncoders._components_without(neighbors, separator))
            for left, right in combinations(components, 2):
                for start, end in product(sorted(left), sorted(right)):
                    clauses.append([-lits[start], -lits[end], *crossing])
        return clauses

    @staticmethod
    def encode_exactly_one_group(
        group_lits_list: list[list[int]],
        count_k: int,
        allocate_aux: Callable[[], int],
    ) -> list[list[int]]:
        """Mã hóa ràng buộc có đúng một nhóm có tổng số literal đúng bằng `count_k`.

        Parameters
        ----------
        group_lits_list : list[list[int]]
            Danh sách các nhóm literal cần kiểm tra.
        count_k : int
            Số lượng mục tiêu mà đúng một nhóm phải đạt được.
        allocate_aux : Callable[[], int]
            Hàm cấp phát chỉ số biến phụ Tseitin mới khi cần.

        Returns
        -------
        list[list[int]]
            Tập mệnh đề CNF sử dụng biến phụ Tseitin để ràng buộc đúng một nhóm thỏa mãn.
        """
        clauses = []
        group_vars = []
        for group in group_lits_list:
            group_var = allocate_aux()
            group_vars.append(group_var)
            # group_var đúng kéo theo nhóm có đúng count_k literal đúng.
            clauses.extend(
                [-group_var, *clause] for clause in ClauseEncoders.encode_exactly(group, count_k)
            )
            # Nếu nhóm có đúng count_k literal đúng thì group_var phải đúng.
            clauses.extend([group_var, *clause] for clause in ClauseEncoders._forbid_count(group, count_k))

        clauses.extend(ClauseEncoders.encode_exactly(group_vars, 1))
        return clauses

    @staticmethod
    def _forbid_count(lits: list[int], k: int) -> list[list[int]]:
        """Tạo một mệnh đề loại trừ cho mỗi mẫu có đúng k literal đúng."""
        if not 0 <= k <= len(lits):
            return []

        clauses = []
        for indices in combinations(range(len(lits)), k):
            true_indices = set(indices)
            clauses.append([-lit if index in true_indices else lit for index, lit in enumerate(lits)])
        return clauses


    @staticmethod
    def _pair_literals_with_cells(lits: list[int], cells: list[str]) -> list[tuple[int, str]]:
        if len(lits) != len(cells) or len(set(cells)) != len(cells):
            raise InvalidClueError("Each cell must be distinct and have a corresponding literal")
        return list(zip(lits, cells))


    @staticmethod
    def _components_without(
        neighbors: list[set[int]], removed: set[int] | frozenset[int]
    ) -> Iterator[set[int]]:
        """Duyệt các thành phần liên thông còn lại sau khi bỏ một tập đỉnh."""
        seen = set(removed)
        for start in range(len(neighbors)):
            if start in seen:
                continue
            component = {start}
            seen.add(start)
            stack = [start]
            while stack:
                for neighbor in neighbors[stack.pop()] - seen:
                    seen.add(neighbor)
                    component.add(neighbor)
                    stack.append(neighbor)
            yield component


    @staticmethod
    def _minimal_separators(neighbors: list[set[int]]) -> Iterator[frozenset[int]]:
        """Liệt kê các tập đỉnh tối tiểu ngăn cách ít nhất một cặp đỉnh."""
        seen: set[frozenset[int]] = set()
        pending: deque[frozenset[int]] = deque()

        def add_boundaries(removed: set[int] | frozenset[int]) -> None:
            for component in ClauseEncoders._components_without(neighbors, removed):
                boundary = frozenset(
                    neighbor
                    for vertex in component
                    for neighbor in neighbors[vertex]
                    if neighbor in removed
                )
                if boundary not in seen:
                    seen.add(boundary)
                    pending.append(boundary)

        # Khởi tạo bằng biên của các thành phần nằm ngoài từng lân cận đóng.
        for vertex, adjacent in enumerate(neighbors):
            add_boundaries(adjacent | {vertex})

        # Mở rộng từ mỗi tập đã biết để tìm các tập ngăn cách còn lại.
        while pending:
            separator = pending.popleft()
            yield separator
            for vertex in sorted(separator):
                add_boundaries(separator | neighbors[vertex])
