# Định nghĩa hệ thống ngoại lệ chuyên biệt cho backend Griductive.


class GriductiveError(Exception):
    # Ngoại lệ cơ sở cho mọi lỗi nghiệp vụ trong hệ thống Griductive.

    pass


class InvalidClueError(GriductiveError):
    # Ngoại lệ phát sinh khi manh mối, mã ô hoặc dữ liệu màn chơi không hợp lệ.

    pass


class SolverTimeoutError(GriductiveError):
    # Ngoại lệ phát sinh khi bộ giải SAT hoặc vòng lặp suy luận vượt quá thời hạn.

    pass
