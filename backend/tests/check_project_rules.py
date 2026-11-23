# Kiểm tra quy định kiến trúc dự án: cấm thư viện SAT ngoài và tuân thủ Information Hiding.

import argparse
import ast
import pathlib
import sys
import tomllib

ROOT_DIR = pathlib.Path(__file__).resolve().parents[2]
APP_DIR = ROOT_DIR / "backend" / "app"
PYPROJECT_PATH = ROOT_DIR / "pyproject.toml"

BANNED_MODULES = {
    "pysat",
    "python_sat",
    "python-sat",
    "z3",
    "z3_solver",
    "z3-solver",
    "pycosat",
    "ortools",
    "cvxpy",
    "scipy",
    "pulp",
}

ISOLATED_REASONING_PACKAGES = {
    "module_cnf",
    "module_dpll",
    "module_agent",
    "module_runner",
}


def check_pyproject() -> list[str]:
    """Kiểm tra danh sách thư viện khai báo trong `pyproject.toml` không chứa SAT solver ngoài.

    Returns
    -------
    list[str]
        Danh sách thông báo vi phạm (rỗng nếu hợp lệ).
    """
    errors: list[str] = []
    if not PYPROJECT_PATH.exists():
        return [f"Missing pyproject.toml at {PYPROJECT_PATH}"]
    data = tomllib.loads(PYPROJECT_PATH.read_text(encoding="utf-8"))
    deps = list(data.get("project", {}).get("dependencies", []))
    for group_deps in data.get("dependency-groups", {}).values():
        deps.extend(group_deps)
    for dep in deps:
        pkg = dep.split(">=")[0].split("==")[0].split("<")[0].split("[")[0].strip().lower()
        if pkg in BANNED_MODULES:
            errors.append(f"Forbidden external solver dependency in pyproject.toml: {dep}")
    return errors


def check_directory(target_dir: pathlib.Path, enforce_hiding: bool) -> list[str]:
    """Quét AST toàn bộ tệp Python trong thư mục để kiểm tra import cấm và cô lập thông tin.

    Parameters
    ----------
    target_dir : pathlib.Path
        Thư mục mã nguồn cần kiểm tra.
    enforce_hiding : bool
        Nếu `True`, cấm import trực tiếp `GameEngine` hoặc `engine.game_engine`.

    Returns
    -------
    list[str]
        Danh sách thông báo vi phạm tìm thấy.
    """
    errors: list[str] = []
    if not target_dir.exists():
        return [f"Target directory not found: {target_dir}"]

    for py_file in sorted(target_dir.rglob("*.py")):
        rel = py_file.relative_to(ROOT_DIR)
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(rel))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0].lower()
                    if top in BANNED_MODULES:
                        errors.append(f"{rel}:{node.lineno} imports banned module '{alias.name}'")
                    if enforce_hiding and (alias.name == "engine.game_engine" or top == "engine"):
                        errors.append(
                            f"{rel}:{node.lineno} violates Information Hiding by importing '{alias.name}'"
                        )
            elif isinstance(node, ast.ImportFrom):
                mod = (node.module or "").lower()
                top = mod.split(".")[0] if mod else ""
                if top in BANNED_MODULES:
                    errors.append(f"{rel}:{node.lineno} imports from banned module '{node.module}'")
                if enforce_hiding and (
                    mod.startswith("engine")
                    or any(alias.name == "GameEngine" for alias in node.names)
                ):
                    errors.append(
                        f"{rel}:{node.lineno} violates Information Hiding by importing from '{node.module}'"
                    )
    return errors


def main() -> int:
    """Thực thi bộ kiểm tra quy định đồ án theo phạm vi module chỉ định.

    Returns
    -------
    int
        Mã thoát `0` nếu đạt chuẩn, `1` nếu phát hiện vi phạm.
    """
    parser = argparse.ArgumentParser(description="Check Griductive backend project rules")
    parser.add_argument(
        "--scope",
        default="all",
        choices=["all", "engine", "module_cnf", "module_dpll", "module_agent", "module_runner"],
        help="Module scope to validate",
    )
    args = parser.parse_args()

    errors = check_pyproject()
    if args.scope == "all":
        for pkg in ("engine", "module_cnf", "module_dpll", "module_agent", "module_runner"):
            errors.extend(
                check_directory(APP_DIR / pkg, enforce_hiding=(pkg in ISOLATED_REASONING_PACKAGES))
            )
    else:
        errors.extend(
            check_directory(
                APP_DIR / args.scope,
                enforce_hiding=(args.scope in ISOLATED_REASONING_PACKAGES),
            )
        )

    if errors:
        for err in errors:
            print(f"[POLICY FAIL] {err}", file=sys.stderr)
        return 1

    print(f"[POLICY PASS] Project rules verified for scope='{args.scope}'.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
