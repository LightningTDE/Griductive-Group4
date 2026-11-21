# Định nghĩa các kiểu liệt kê cốt lõi cho trạng thái, manh mối và vùng trên lưới Griductive.

from enum import Enum


class VerdictStatus(Enum):
    """Trạng thái phán quyết logic của một nhân vật trên bàn chơi.

    Attributes
    ----------
    CRIMINAL : str
        Nhân vật chắc chắn là tội phạm.
    INNOCENT : str
        Nhân vật chắc chắn là người vô tội.
    UNKNOWN : str
        Chưa đủ dữ kiện để chứng minh tội phạm hay vô tội.
    INCONSISTENT : str
        Cơ sở tri thức hiện tại đang mâu thuẫn.
    """

    CRIMINAL = "CRIMINAL"
    INNOCENT = "INNOCENT"
    UNKNOWN = "UNKNOWN"
    INCONSISTENT = "INCONSISTENT"


class MoveValidationResult(Enum):
    """Kết quả kiểm chứng nước đi phán quyết do người chơi gửi lên.

    Attributes
    ----------
    ACCEPTED : str
        Phán quyết khớp hoàn toàn với hệ quả logic bắt buộc.
    NOT_PROVABLE : str
        Chưa đủ bằng chứng logic để suy ra phán quyết này.
    CONTRADICTED : str
        Phán quyết trái ngược với hệ quả logic từ các manh mối đã mở.
    INCONSISTENT : str
        Cơ sở tri thức hiện tại mâu thuẫn, không thể kiểm chứng.
    """

    ACCEPTED = "ACCEPTED"
    NOT_PROVABLE = "NOT_PROVABLE"
    CONTRADICTED = "CONTRADICTED"
    INCONSISTENT = "INCONSISTENT"


class ClueType(Enum):
    """Phân loại các dạng ràng buộc manh mối được hỗ trợ trong Griductive.

    Attributes
    ----------
    FACT : str
        Khẳng định trực tiếp trạng thái của một ô.
    SAME : str
        Hai ô có cùng trạng thái tội phạm hoặc vô tội.
    DIFFERENT : str
        Hai ô có trạng thái trái ngược nhau.
    EXACTLY : str
        Số ô thỏa thuộc tính mục tiêu trong vùng bằng đúng `count_k`.
    AT_LEAST : str
        Số ô thỏa thuộc tính mục tiêu trong vùng lớn hơn hoặc bằng `count_k`.
    AT_MOST : str
        Số ô thỏa thuộc tính mục tiêu trong vùng nhỏ hơn hoặc bằng `count_k`.
    PARITY : str
        Tính chẵn hoặc lẻ của số ô thỏa thuộc tính trong vùng.
    COMPARE_REGION : str
        So sánh số lượng ô thỏa thuộc tính giữa hai vùng.
    CONNECTED : str
        Các ô thỏa thuộc tính trong vùng liên thông 4 hướng với nhau.
    BOTH_NEIGHBORS : str
        Có đúng hai ô thỏa thuộc tính trong vùng và chúng kề nhau 8 hướng.
    IS_ONE_OF : str
        Một ô xác định nằm trong nhóm có số lượng hoặc thuộc tính mục tiêu.
    SHARE_COUNT : str
        Số ô thỏa thuộc tính chung trong vùng giữa hai nhân vật.
    EXACTLY_ONE_GROUP : str
        Đúng một nhóm con trong danh sách nhóm có số ô thỏa thuộc tính bằng `count_k`.
    FLAVOR : str
        Lời thoại minh họa không áp đặt ràng buộc logic.
    """

    FACT = "FACT"
    SAME = "SAME"
    DIFFERENT = "DIFFERENT"
    EXACTLY = "EXACTLY"
    AT_LEAST = "AT_LEAST"
    AT_MOST = "AT_MOST"
    PARITY = "PARITY"
    COMPARE_REGION = "COMPARE_REGION"
    CONNECTED = "CONNECTED"
    BOTH_NEIGHBORS = "BOTH_NEIGHBORS"
    IS_ONE_OF = "IS_ONE_OF"
    SHARE_COUNT = "SHARE_COUNT"
    EXACTLY_ONE_GROUP = "EXACTLY_ONE_GROUP"
    FLAVOR = "FLAVOR"


class CompareOperator(Enum):
    """Toán tử so sánh lực lượng giữa hai vùng trên lưới.

    Attributes
    ----------
    EQ : str
        Bằng nhau (`==`).
    NE : str
        Khác nhau (`!=`).
    GT : str
        Lớn hơn (`>`).
    GE : str
        Lớn hơn hoặc bằng (`>=`).
    LT : str
        Nhỏ hơn (`<`).
    LE : str
        Nhỏ hơn hoặc bằng (`<=`).
    """

    EQ = "=="
    NE = "!="
    GT = ">"
    GE = ">="
    LT = "<"
    LE = "<="


class RegionType(Enum):
    """Các kiểu xác định tập hợp ô (vùng) trên bàn chơi.

    Attributes
    ----------
    ROW : str
        Toàn bộ các ô thuộc một hàng chỉ định.
    COL : str
        Toàn bộ các ô thuộc một cột chỉ định.
    NEIGHBORS : str
        Các ô lân cận 8 hướng quanh một ô tâm.
    EXPLICIT : str
        Danh sách mã ô được liệt kê tường minh.
    COMMON_NEIGHBORS : str
        Các ô lân cận 8 hướng chung của hai ô.
    CORNERS : str
        Bốn ô góc của lưới.
    EDGES : str
        Các ô nằm trên đường viền của lưới.
    BETWEEN : str
        Các ô nằm giữa hai ô cùng hàng hoặc cùng cột.
    PROFESSION : str
        Tập các ô có cùng nghề nghiệp chỉ định.
    DIRECTION : str
        Các ô nằm theo một hướng (`above`, `below`, `left`, `right`) tính từ ô tâm.
    """

    ROW = "ROW"
    COL = "COL"
    NEIGHBORS = "NEIGHBORS"
    EXPLICIT = "EXPLICIT"
    COMMON_NEIGHBORS = "COMMON_NEIGHBORS"
    CORNERS = "CORNERS"
    EDGES = "EDGES"
    BETWEEN = "BETWEEN"
    PROFESSION = "PROFESSION"
    DIRECTION = "DIRECTION"


class LoopTerminalState(Enum):
    """Trạng thái kết thúc của vòng lặp tự động suy luận.

    Attributes
    ----------
    SOLVED : str
        Toàn bộ các ô trên bàn chơi đã được suy luận xong.
    STUCK_AMBIGUOUS : str
        Không còn ô nào có thể suy luận chắc chắn từ manh mối hiện tại.
    INCONSISTENT_KB : str
        Cơ sở tri thức công khai bị mâu thuẫn.
    TIMEOUT : str
        Quá trình suy luận vượt quá thời hạn cho phép.
    """

    SOLVED = "SOLVED"
    STUCK_AMBIGUOUS = "STUCK_AMBIGUOUS"
    INCONSISTENT_KB = "INCONSISTENT_KB"
    TIMEOUT = "TIMEOUT"
