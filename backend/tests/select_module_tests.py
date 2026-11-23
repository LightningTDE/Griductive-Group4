# Xác định biểu thức lọc `pytest -k` tương ứng các tệp nguồn thay đổi trong một PR theo từng module.

import argparse
import sys

MODULE_FILE_TO_EXPR: dict[str, dict[str, str]] = {
    "cnf": {
        "backend/app/module_cnf/var_manager.py": "variable_manager",
        "backend/app/module_cnf/region_resolver.py": "region_resolver",
        "backend/app/module_cnf/clause_encoders.py": "clause_encoders",
        "backend/app/module_cnf/semantic_evaluator.py": "semantic_evaluator",
        "backend/app/module_cnf/kb_builder.py": "kb_builder",
    },
    "dpll": {
        "backend/app/module_dpll/clause_reducer.py": "clause_reducer",
        "backend/app/module_dpll/propagator.py": "unit_propagator",
        "backend/app/module_dpll/heuristics.py": "variable_selector",
        "backend/app/module_dpll/dpll_solver.py": "dpll_solver",
    },
    "agent": {
        "backend/app/module_agent/entailment_classifier.py": "entailment_classifier",
        "backend/app/module_agent/move_validator.py": "move_validator",
        "backend/app/module_agent/hint_service.py": "hint_service",
        "backend/app/module_agent/uniqueness_checker.py": "uniqueness_checker",
    },
    "runner": {
        "backend/app/module_runner/deduction_loop.py": "deduction_runner",
        "backend/app/module_runner/trace_recorder.py": "trace_recorder",
        "backend/app/module_runner/experiment_runner.py": "experiment_runner",
    },
}

MODULE_PREFIX: dict[str, str] = {
    "cnf": "backend/app/module_cnf/",
    "dpll": "backend/app/module_dpll/",
    "agent": "backend/app/module_agent/",
    "runner": "backend/app/module_runner/",
}


def compute_pytest_expr(module: str, changed_files: list[str]) -> str:
    """Tính biểu thức `-k` cho `pytest` dựa trên danh sách tệp thay đổi trong PR.

    Chỉ thu hẹp bài test khi PR có sửa cụ thể một hoặc nhiều tệp thành phần trong module.
    Nếu PR sửa tệp Facade (`logic_agent.py`), không có tệp con khớp, hoặc chạy ngoài PR,
    trả về chuỗi rỗng để chạy toàn bộ bộ test của module.

    Parameters
    ----------
    module : str
        Tên module (`cnf`, `dpll`, `agent` hoặc `runner`).
    changed_files : list[str]
        Danh sách đường dẫn tương đối các tệp thay đổi trong PR.

    Returns
    -------
    str
        Biểu thức `-k` dạng `"expr1 or expr2"`, hoặc chuỗi rỗng để chạy toàn bộ.
    """
    prefix = MODULE_PREFIX[module]
    mapping = MODULE_FILE_TO_EXPR[module]

    module_files = [
        f.strip().replace("\\", "/")
        for f in changed_files
        if f.strip().replace("\\", "/").startswith(prefix)
    ]
    if not module_files:
        return ""

    # Nếu PR sửa logic_agent.py (Facade của cả module_agent) thì chạy toàn bộ test_agent.py.
    if module == "agent" and "backend/app/module_agent/logic_agent.py" in module_files:
        return ""

    matched: list[str] = []
    for path in module_files:
        expr = mapping.get(path)
        if expr and expr not in matched:
            matched.append(expr)

    return " or ".join(matched)


def main() -> int:
    """Đọc danh sách tệp thay đổi từ tham số hoặc stdin và in biểu thức `pytest -k`.

    Returns
    -------
    int
        Mã thoát `0` khi xử lý xong.
    """
    parser = argparse.ArgumentParser(description="Compute pytest -k filter from changed PR files")
    parser.add_argument("--module", required=True, choices=sorted(MODULE_FILE_TO_EXPR.keys()))
    parser.add_argument("files", nargs="*", help="Changed file paths (or read from stdin if omitted)")
    args = parser.parse_args()

    files = list(args.files)
    if not files and not sys.stdin.isatty():
        files = [line.strip() for line in sys.stdin if line.strip()]

    print(compute_pytest_expr(args.module, files))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
