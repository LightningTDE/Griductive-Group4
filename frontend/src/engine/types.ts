/**
 * Định nghĩa toàn bộ kiểu dữ liệu cốt lõi cho engine suy luận Griductive:
 * trạng thái nghi phạm, phạm vi vùng lưới, biểu thức manh mối, bàn chơi, spotlight và kết quả kiểm định.
 */

// Trạng thái ẩn của một nghi phạm trên lưới (`criminal` hoặc `innocent`).
export type Trait = "criminal" | "innocent";
// Giới tính nhân vật dùng để sinh ảnh đại diện phù hợp.
export type Gender = "male" | "female";
// Mã ngôn ngữ giao diện và nội dung manh mối được hỗ trợ.
export type Locale = "en" | "vi";
// Mã kích thước màn chơi hợp lệ.
export type LevelId = "3x3" | "3x4" | "4x4" | "5x5";

// Bốn hướng trực giao trên lưới.
export type Direction = "above" | "below" | "left" | "right";
// Loại nhóm phân hoạch trên toàn lưới dùng cho manh mối so sánh đơn vị.
export type GroupUnitType = "row" | "col" | "profession";

/**
 * Mô tả phạm vi tập hợp ô (vùng) được manh mối tham chiếu trên lưới.
 * `row` và `col` đánh số từ 1 (`1..height` và `1..width`); chỉ số nhân vật đánh số từ 0.
 */
export type UnitScope =
  | { kind: "row"; row: number } // 1-indexed (1..height)
  | { kind: "col"; col: number } // 1-indexed (1..width)
  | { kind: "neighbor"; person: number }
  | { kind: "common_neighbors"; a: number; b: number }
  | { kind: "between"; a: number; b: number }
  | { kind: "profession"; profession: string }
  | { kind: "corner" }
  | { kind: "edge" }
  | { kind: "above"; person: number }
  | { kind: "below"; person: number }
  | { kind: "left"; person: number }
  | { kind: "right"; person: number };

/**
 * Biểu diễn nguyên tử logic của một lời khai (manh mối) gắn trên thẻ nghi phạm.
 * Mỗi biến thể `atom` tương ứng với một dạng ràng buộc logic hoặc câu thoại trang trí (`flavor`).
 */
export type ClueAtom =
  | { atom: "flavor"; flavorId: number }
  | { atom: "has_trait"; person: number; trait: Trait }
  | { atom: "same_status"; a: number; b: number }
  | { atom: "different_status"; a: number; b: number }
  | { atom: "all_traits_connected_in_unit"; unit: UnitScope; trait: Trait }
  | { atom: "number_of_traits_in_unit"; unit: UnitScope; trait: Trait; count: number }
  | { atom: "min_number_of_traits_in_unit"; unit: UnitScope; trait: Trait; count: number }
  | { atom: "max_number_of_traits_in_unit"; unit: UnitScope; trait: Trait; count: number }
  | { atom: "odd_number_of_traits_in_unit"; unit: UnitScope; trait: Trait }
  | { atom: "even_number_of_traits_in_unit"; unit: UnitScope; trait: Trait }
  | { atom: "more_traits_in_unit_than_unit"; unitA: UnitScope; unitB: UnitScope; trait: Trait }
  | { atom: "equal_number_of_traits_in_units"; unitA: UnitScope; unitB: UnitScope; trait: Trait }
  | { atom: "is_one_of_n_traits_in_unit"; person: number; unit: UnitScope; trait: Trait; count: number }
  | { atom: "both_traits_are_neighbors_in_unit"; unit: UnitScope; trait: Trait }
  | { atom: "units_share_n_traits"; unitA: UnitScope; unitB: UnitScope; trait: Trait; count: number }
  | { atom: "only_one_unit_has_exactly_n_traits"; unitType: GroupUnitType; trait: Trait; count: number }
  | { atom: "all_dir_to_profession_has_trait"; profession: string; dir: Direction; trait: Trait }
  | { atom: "only_one_person_in_unit_has_exactly_n_trait_neighbors"; unit: UnitScope; trait: Trait; count: number };

// Thông tin hiển thị và manh mối của một thẻ nghi phạm trên lưới.
export interface PuzzleCard {
  // Tên nhân vật hiển thị trên thẻ.
  name: string;
  // Nghề nghiệp gốc bằng tiếng Anh dùng cho gom nhóm logic và dịch hiển thị.
  profession: string;
  // Giới tính nhân vật để sinh avatar tương ứng.
  gender: Gender;
  // Manh mối logic hoặc câu thoại trang trí được tiết lộ khi lật thẻ.
  clue: ClueAtom;
}

// Cấu trúc dữ liệu hoàn chỉnh của một bàn chơi Griductive.
export interface GriductivePuzzle {
  // Mã định danh duy nhất của bàn chơi (dạng `<level>-<seed>`).
  id: string;
  // Cấp độ kích thước lưới.
  level: LevelId;
  // Hạt giống ngẫu nhiên dùng để tái tạo bàn chơi.
  seed: number;
  // Số cột của lưới.
  width: number;
  // Số hàng của lưới.
  height: number;
  // Điểm độ khó hiển thị (1..8).
  difficulty: number; // 1..7
  // Mảng trạng thái nghiệm đúng tương ứng từng chỉ số ô theo thứ tự row-major.
  traits: Trait[];
  // Danh sách thẻ nghi phạm theo thứ tự row-major.
  cards: PuzzleCard[];
  // Danh sách chỉ số các ô được mở sẵn ngay khi bắt đầu màn chơi.
  initialReveals: number[];
}

// Màu ghi chú nháp người chơi có thể gắn lên thẻ chưa lật.
export type MarkColor = "criminal" | "innocent" | "amber" | "blue" | "violet";

// Vai trò ngữ nghĩa của một nhóm ô khi bật chế độ Spotlight cho manh mối.
export type SpotlightRole = "anchor" | "subject" | "target" | "person" | "group";

// Một nhóm ô được tô màu đồng bộ khi người chơi soi sáng (Spotlight) một manh mối.
export interface SpotlightGroup {
  // Vai trò ngữ nghĩa của nhóm ô trong câu manh mối.
  role: SpotlightRole;
  // Danh sách chỉ số ô thuộc nhóm.
  cells: number[];
  // Biến CSS màu viền/nhấn dùng chung giữa văn bản manh mối và viền thẻ.
  color: string;
}

/**
 * Kết quả kiểm định logic đối với một phán quyết của người chơi.
 * - `forced-correct`: Manh mối hiện có chứng minh chắc chắn phán quyết là đúng.
 * - `ruled-out`: Manh mối hiện có bác bỏ phán quyết (chứng minh trạng thái ngược lại).
 * - `not-provable`: Manh mối hiện có chưa đủ để chứng minh phán quyết.
 */
export type ValidationOutcome =
  | { status: "forced-correct" }
  | { status: "ruled-out" } // clues force the opposite -> "That's not it"
  | { status: "not-provable" }; // clues do not yet force verdict -> "Conclusion not possible"

// Kết quả gợi ý suy luận gồm tập thẻ manh mối tối giản và ô mục tiêu tiếp theo.
export interface HintResult {
  // Danh sách chỉ số các thẻ đã lật cần kết hợp để suy luận.
  clueCards: number[];
  // Chỉ số ô nghi phạm có thể chứng minh tiếp theo.
  target: number;
}
