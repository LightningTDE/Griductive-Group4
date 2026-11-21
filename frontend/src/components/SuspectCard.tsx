"use client";

/**
 * Component thẻ nghi phạm hai mặt có hiệu ứng lật 3D, hỗ trợ ghi chú màu nháp,
 * viền Spotlight đa sắc/nét đứt, tương tác lọc cụm từ manh mối và gạch bỏ lời khai đã dùng.
 */
import { useEffect, useRef, useState } from "react";
import { Check, Search } from "lucide-react";
import type { ClueSegment } from "@/engine/clues";
import { translateProfession } from "@/engine/clues";
import type { Gender, Locale, MarkColor, Trait } from "@/engine/types";
import { PersonAvatar } from "./PersonAvatar";

// Cấu hình hiển thị viền nổi bật (Spotlight hoặc Gợi ý) bao quanh thẻ nghi phạm.
export interface CardRingStyle {
  // Danh sách mã/biến màu cho viền (1 màu đơn, 2 màu chéo hoặc >=3 màu conic).
  colors: string[];
  // Hiển thị viền nét đứt (thường dùng cho thẻ manh mối trong Gợi ý).
  dashed?: boolean;
  // Tăng độ dày viền để nhấn mạnh nhóm hoặc mục tiêu đang chọn.
  strong?: boolean;
}

// Bảng ánh xạ màu ghi chú nháp (`MarkColor`) sang mã màu nền và nhãn mô tả.
const MARK_SWATCHES: Record<MarkColor, { bg: string; label: string }> = {
  criminal: { bg: "#ff4d4d", label: "Criminal hunch" },
  innocent: { bg: "#46c988", label: "Innocent hunch" },
  amber: { bg: "#e6b64a", label: "Amber note" },
  blue: { bg: "#64a8de", label: "Blue note" },
  violet: { bg: "#c081e2", label: "Violet note" },
};

// Thuộc tính đầu vào cho component `SuspectCard`.
export interface SuspectCardProps {
  // Chỉ số ô của nghi phạm trong mảng lưới.
  index: number;
  // Tên nhân vật nghi phạm.
  name: string;
  // Tên nghề nghiệp gốc bằng tiếng Anh.
  profession: string;
  // Giới tính nhân vật để sinh avatar.
  gender: Gender;
  // Mã tọa độ ô (ví dụ `"A1"`).
  code: string;
  // Ngôn ngữ hiển thị hiện tại (`"en"` hoặc `"vi"`).
  locale: Locale;
  // Trạng thái đã được tiết lộ (`criminal`/`innocent`), hoặc `undefined` nếu chưa lật.
  revealedTrait?: Trait;
  // Các đoạn văn bản manh mối kèm màu Spotlight của mặt sau thẻ.
  clueSegments: ClueSegment[];
  // Cho biết lời khai trên thẻ chỉ là câu thoại trang trí (`flavor`).
  isFlavor: boolean;
  // Màu ghi chú nháp đang gắn lên mặt trước thẻ chưa lật.
  mark?: MarkColor;
  // Cờ bật chế độ đánh dấu nháp thay vì mở hộp thoại phán quyết.
  markMode: boolean;
  // Làm mờ thẻ khi không thuộc phạm vi Spotlight/Gợi ý hiện hành.
  faded: boolean;
  // Đánh dấu thẻ đang là tâm điểm Spotlight được chọn.
  focused: boolean;
  // Gạch ngang nội dung manh mối đã được người chơi đánh dấu hoàn tất.
  dismissed: boolean;
  // Kích hoạt hoạt ảnh rung báo lỗi khi phán quyết bị từ chối.
  shaking: boolean;
  // Kích hoạt hiệu ứng nổi bật và dấu tích xanh ngay sau khi thẻ vừa lật thành công.
  justFlipped?: boolean;
  // Chỉ số nhóm Spotlight đang được khóa lọc trên thẻ (nếu có).
  activeGroupIndex?: number | null;
  // Cấu hình viền nổi bật Spotlight/Gợi ý áp dụng lên thẻ.
  ring?: CardRingStyle;
  // Chế độ thu gọn kích thước chữ và avatar cho lưới lớn (`5x5`).
  compact: boolean;
  // Hàm xử lý khi người chơi nhấp vào thẻ.
  onClick: () => void;
  // Hàm bật/tắt trạng thái gạch bỏ lời khai (chuột phải hoặc nhấn giữ).
  onToggleDismiss: () => void;
  // Hàm bật/tắt khóa lọc một nhóm cụm từ Spotlight trên thẻ đang focus.
  onToggleGroup?: (groupIndex: number) => void;
}

/**
 * Component hiển thị một thẻ nghi phạm với mặt trước (chưa xác định) và mặt sau (đã xác định kèm lời khai).
 *
 * @param props Các thuộc tính trạng thái và callback tương tác của thẻ (`SuspectCardProps`).
 * @returns Phần tử `<button>` đại diện cho thẻ nghi phạm trên lưới.
 */
export function SuspectCard({
  name,
  profession,
  gender,
  code,
  locale,
  revealedTrait,
  clueSegments,
  mark,
  markMode,
  faded,
  focused,
  dismissed,
  shaking,
  justFlipped = false,
  activeGroupIndex = null,
  ring,
  compact,
  onClick,
  onToggleDismiss,
  onToggleGroup,
}: SuspectCardProps) {
  const flipped = revealedTrait !== undefined;
  const profLabel = translateProfession(profession, locale);
  const holdTimer = useRef<number | null>(null);
  const holdTriggered = useRef(false);

  const clearHold = () => {
    if (holdTimer.current !== null) {
      window.clearTimeout(holdTimer.current);
      holdTimer.current = null;
    }
  };

  const handlePointerDown = () => {
    if (!flipped) return;
    holdTriggered.current = false;
    holdTimer.current = window.setTimeout(() => {
      holdTriggered.current = true;
      onToggleDismiss();
    }, 450);
  };

  const handleClick = () => {
    if (holdTriggered.current) {
      holdTriggered.current = false;
      return;
    }
    onClick();
  };

  const [cachedRing, setCachedRing] = useState<CardRingStyle | undefined>(ring);
  useEffect(() => {
    if (ring && ring.colors.length > 0) {
      setCachedRing(ring);
    }
  }, [ring]);

  const isRingActive = Boolean(ring && ring.colors.length > 0);
  const visualRing = isRingActive ? ring : cachedRing;

  const ringWidth = visualRing?.strong ? 3 : 2.5;
  const ringBackground =
    visualRing && visualRing.colors.length > 0 && !visualRing.dashed
      ? visualRing.colors.length === 2
        ? `linear-gradient(135deg, ${visualRing.colors[0]} 0% 50%, ${visualRing.colors[1]} 50% 100%)`
        : visualRing.colors.length > 2
          ? `conic-gradient(${visualRing.colors
              .map(
                (c, i) =>
                  `${c} ${(i * 100) / visualRing.colors.length}% ${
                    ((i + 1) * 100) / visualRing.colors.length
                  }%`
              )
              .join(", ")})`
          : undefined
      : undefined;

  const statusText = flipped
    ? revealedTrait === "criminal"
      ? locale === "vi"
        ? "tội phạm"
        : "criminal"
      : locale === "vi"
        ? "vô tội"
        : "innocent"
    : locale === "vi"
      ? "chưa xác định"
      : "unidentified";

  return (
    <button
      type="button"
      data-testid={`suspect-card-${code}`}
      data-flipped={flipped ? "true" : "false"}
      data-ring={isRingActive ? ring!.colors.join(",") : ""}
      data-ring-dashed={isRingActive && ring?.dashed ? "true" : "false"}
      aria-label={`${code} ${name}, ${profLabel}, ${statusText}`}
      aria-pressed={focused}
      onClick={handleClick}
      onContextMenu={(e) => {
        if (!flipped) return;
        e.preventDefault();
        onToggleDismiss();
      }}
      onPointerDown={handlePointerDown}
      onPointerUp={clearHold}
      onPointerLeave={clearHold}
      onPointerCancel={clearHold}
      className={`group relative aspect-[3/3.45] w-full select-none rounded-[11px] text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--kw-coral)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--paper)] ${
        markMode && !flipped ? "cursor-crosshair" : "cursor-pointer"
      } ${focused ? "z-20" : "z-0 hover:z-10"} ${
        faded
          ? "opacity-25 transition-opacity duration-[400ms] ease-[cubic-bezier(0.22,1,0.36,1)]"
          : "opacity-100 transition-opacity duration-[400ms] ease-[cubic-bezier(0.22,1,0.36,1)]"
      } ${shaking ? "animate-card-shake" : ""}`}
    >
      {/* Shared scale / focus / flip-pop wrapper so outer ring & card faces move together cleanly */}
      <div
        className={`relative h-full w-full rounded-[11px] transition-[transform,translate,scale,box-shadow] duration-[340ms] ease-[cubic-bezier(0.22,1,0.36,1)] ${
          focused
            ? "-translate-y-0.5 scale-[1.045] group-hover:scale-[1.055] group-active:scale-[1.01] shadow-[0_14px_30px_-6px_rgba(0,0,0,0.65)]"
            : "group-hover:-translate-y-0.5 group-hover:scale-[1.035] group-hover:shadow-[0_10px_22px_-8px_rgba(0,0,0,0.45)] group-active:translate-y-0 group-active:scale-[0.975]"
        } ${justFlipped ? "animate-card-flip-pop" : ""}`}
      >
        {/* Spotlight / Hint Ring Overlay (persistent element for smooth fade-in & fade-out) */}
        <span
          data-testid={`card-ring-${code}`}
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 z-20 rounded-[11px] transition-[opacity,transform,box-shadow,border-color] duration-[400ms] ease-[cubic-bezier(0.22,1,0.36,1)]"
          style={{
            opacity: isRingActive ? 1 : 0,
            transform: isRingActive ? "scale(1)" : "scale(0.985)",
            ...(!visualRing || visualRing.colors.length === 0
              ? {}
              : visualRing.dashed
                ? { border: `${ringWidth}px dashed ${visualRing.colors[0]}` }
                : ringBackground
                  ? {
                      background: ringBackground,
                      padding: `${ringWidth}px`,
                      WebkitMask:
                        "linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0)",
                      WebkitMaskComposite: "xor",
                      maskComposite: "exclude",
                    }
                  : {
                      boxShadow: `inset 0 0 0 ${ringWidth}px ${visualRing.colors[0]}`,
                    }),
          }}
        />

        {/* Focused Spotlight magnifier badge */}
        {focused && (
          <span
            aria-hidden="true"
            data-testid={`focus-badge-${code}`}
            className="pointer-events-none absolute -top-2 -right-2 z-30 flex h-5 w-5 items-center justify-center rounded-full border-2 border-[var(--ink)] bg-[var(--paper)] text-[var(--ink)] shadow-sm"
          >
            <Search className="h-2.5 w-2.5" strokeWidth={2.75} />
          </span>
        )}

        {/* Flip completion checkmark tick overlay */}
        {justFlipped && flipped && (
          <span
            data-testid={`flip-tick-${code}`}
            aria-hidden="true"
            className="animate-tick-badge-pop pointer-events-none absolute inset-0 z-30 flex items-center justify-center"
          >
            <span className="flex h-8 w-8 items-center justify-center rounded-full bg-[#46c988] text-[#0c2c1e] shadow-md ring-2 ring-black/25">
              <Check className="h-5 w-5" strokeWidth={3} />
            </span>
          </span>
        )}

        {/* 3D Flip Perspective + Faces Container */}
        <div className="relative h-full w-full" style={{ perspective: "1100px" }}>
          <div
            data-testid={`flip-inner-${code}`}
            style={{
              transformStyle: "preserve-3d",
              transform: flipped ? "rotateY(180deg)" : "rotateY(0deg)",
            }}
            className="relative h-full w-full transition-transform duration-[560ms] ease-[cubic-bezier(0.22,1,0.36,1)]"
          >
            {/* FRONT FACE (Unidentified) */}
            <div
              aria-hidden={flipped}
              style={{
                backfaceVisibility: "hidden",
                WebkitBackfaceVisibility: "hidden",
              }}
              className={`absolute inset-0 flex flex-col items-center justify-center overflow-hidden rounded-[11px] border-2 border-[var(--kw-line)] bg-[var(--card)] px-1.5 py-1.5 ${
                flipped ? "pointer-events-none" : ""
              }`}
            >
              <span className="absolute top-1 left-1.5 font-mono text-[10px] font-bold tracking-[0.03em] text-[var(--ink2)]">
                {code}
              </span>

              {mark && (
                <span
                  data-testid={`mark-dot-${code}`}
                  title={MARK_SWATCHES[mark].label}
                  className="absolute top-1.5 right-1.5 h-2.5 w-2.5 rounded-[3px] ring-1 ring-black/30"
                  style={{ backgroundColor: MARK_SWATCHES[mark].bg }}
                />
              )}

              <PersonAvatar
                name={name}
                gender={gender}
                className={
                  compact
                    ? "mt-2 h-[clamp(30px,5.2vw,44px)] w-[clamp(30px,5.2vw,44px)] shrink-0"
                    : "mt-2 h-[clamp(38px,6vw,54px)] w-[clamp(38px,6vw,54px)] shrink-0"
                }
              />
              <span className="mt-1.5 text-center font-sans text-[clamp(12px,1.5vw,15px)] leading-[1.05] font-bold text-[var(--ink)]">
                {name}
              </span>
              <span className="mt-[2px] text-center font-mono text-[9.5px] font-bold tracking-[0.02em] text-[var(--ink2)]">
                {profLabel}
              </span>
            </div>

            {/* BACK FACE (Identified + Clue) */}
            <div
              aria-hidden={!flipped}
              style={{
                backfaceVisibility: "hidden",
                WebkitBackfaceVisibility: "hidden",
                transform: "rotateY(180deg)",
              }}
              className={`absolute inset-0 flex flex-col justify-between overflow-hidden rounded-[11px] border-2 px-1.5 py-1.5 ${
                flipped ? "" : "pointer-events-none"
              } ${
                revealedTrait === "innocent"
                  ? "border-[var(--kw-mint-shadow)] bg-[color-mix(in_srgb,var(--kw-mint)_16%,var(--card))]"
                  : "border-[var(--kw-criminal-shadow)] bg-[color-mix(in_srgb,var(--kw-criminal)_20%,var(--card))]"
              }`}
            >
            <span className="absolute top-1 left-1.5 font-mono text-[10px] font-bold tracking-[0.03em] text-[var(--ink2)]">
              {code}
            </span>

            <div className="flex w-full items-center justify-center gap-1 pt-0.5 pl-3">
              <PersonAvatar
                name={name}
                gender={gender}
                className="h-[clamp(18px,3vw,25px)] w-[clamp(18px,3vw,25px)] shrink-0"
              />
              <div className="min-w-0">
                <p className="truncate font-sans text-[clamp(10px,1.2vw,12px)] leading-[1.05] font-bold text-[var(--ink)]">
                  {name}
                </p>
                <p className="truncate font-mono text-[9px] leading-none font-bold tracking-[0.02em] text-[var(--ink2)]">
                  {profLabel}
                </p>
              </div>
            </div>

            <div className="flex flex-1 items-center justify-center pt-1">
              <p
                className={`line-clamp-6 px-[3px] py-[3px] text-center font-sans leading-[1.35] font-normal ${
                  compact
                    ? "text-[clamp(9px,1vw,11px)]"
                    : "text-[clamp(10px,1.15vw,12px)]"
                } ${
                  dismissed
                    ? "text-[var(--ink2)] line-through opacity-40"
                    : "text-[var(--ink)]"
                }`}
              >
                {clueSegments.map((seg, i) => {
                  const hasGroup =
                    focused && seg.color && seg.groupIndex !== undefined;
                  if (focused && seg.color) {
                    const isSelected =
                      activeGroupIndex !== null &&
                      activeGroupIndex === seg.groupIndex;
                    const isDimmedByOther =
                      activeGroupIndex !== null &&
                      activeGroupIndex !== seg.groupIndex;

                    if (hasGroup) {
                      const gIdx = seg.groupIndex!;
                      return (
                        <span
                          key={i}
                          role="button"
                          tabIndex={0}
                          data-testid={`clue-pill-${code}-${gIdx}`}
                          onClick={(e) => {
                            e.stopPropagation();
                            onToggleGroup?.(gIdx);
                          }}
                          onKeyDown={(e) => {
                            if (e.key === "Enter" || e.key === " ") {
                              e.preventDefault();
                              e.stopPropagation();
                              onToggleGroup?.(gIdx);
                            }
                          }}
                          className={`inline cursor-pointer rounded-[3px] font-bold [-webkit-box-decoration-break:clone] [box-decoration-break:clone] transition-[opacity,box-shadow,background-color] duration-[360ms] ease-[cubic-bezier(0.22,1,0.36,1)] hover:underline hover:decoration-current/60 hover:underline-offset-2 ${
                            isDimmedByOther ? "opacity-40" : "opacity-100"
                          }`}
                          style={{
                            color: seg.color,
                            boxShadow: isSelected
                              ? `0 0 0 1.5px ${seg.color}`
                              : "0 0 0 0px transparent",
                            backgroundColor: isSelected
                              ? `color-mix(in srgb, ${seg.color} 18%, transparent)`
                              : "transparent",
                          }}
                        >
                          {seg.text}
                        </span>
                      );
                    }

                    return (
                      <span
                        key={i}
                        className="font-bold"
                        style={{ color: seg.color }}
                      >
                        {seg.text}
                      </span>
                    );
                  }
                  return <span key={i}>{seg.text}</span>;
                })}
              </p>
            </div>
          </div>
          </div>
        </div>
      </div>
    </button>
  );
}
