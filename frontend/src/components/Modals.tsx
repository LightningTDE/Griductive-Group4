"use client";

/**
 * Tập hợp các hộp thoại (dialog) và bottom sheet dùng trong Griductive:
 * phán quyết nghi phạm, thông báo bác bỏ/chưa đủ chứng minh, tạm dừng, hướng dẫn nhanh,
 * cách chơi chi tiết, cài đặt, thống kê thành tích và màn hình chiến thắng.
 */
import { useEffect, useState } from "react";
import {
  AlertTriangle,
  ArrowRight,
  Ban,
  BarChart3,
  Check,
  Clock,
  FileText,
  Globe,
  HelpCircle,
  Moon,
  Pause,
  Play,
  RotateCcw,
  Search,
  Share2,
  Sparkles,
  UserCheck,
  Volume2,
  X,
} from "lucide-react";
import type { Messages } from "@/i18n/messages";
import { LEVEL_LABELS } from "@/i18n/messages";
import type { Gender, LevelId, Locale, Trait } from "@/engine/types";
import { translateProfession } from "@/engine/clues";
import { PersonAvatar } from "./PersonAvatar";

/**
 * Khung modal nền tảng quản lý hiệu ứng mở/đóng mượt, lớp phủ mờ, đóng bằng phím `Escape`
 * và hỗ trợ hai biến thể giao diện `dialog` (hộp thoại giữa màn hình) hoặc `sheet` (bottom sheet).
 *
 * @param props Thuộc tính cấu hình khung modal.
 * @param props.open Trạng thái hiển thị modal.
 * @param props.onClose Callback đóng modal khi nhấn nền ngoài hoặc phím `Escape`.
 * @param props.maxWidth Lớp Tailwind giới hạn chiều rộng tối đa của panel.
 * @param props.ariaLabel Nhãn trợ năng `aria-label` cho hộp thoại.
 * @param props.variant Kiểu bố cục (`"dialog"` hoặc `"sheet"`).
 * @param props.testId Thuộc tính `data-testid` phục vụ kiểm thử tự động.
 * @param props.panelClassName Lớp CSS bổ sung cho khung nội dung.
 * @param props.children Nội dung hiển thị bên trong modal.
 * @returns Cấu trúc overlay hộp thoại hoặc `null` khi đã đóng hoàn toàn.
 */
function ModalShell({
  open,
  onClose,
  maxWidth = "max-w-[360px]",
  ariaLabel,
  variant = "dialog",
  testId,
  panelClassName = "",
  children,
}: {
  open: boolean;
  onClose: () => void;
  maxWidth?: string;
  ariaLabel: string;
  variant?: "dialog" | "sheet";
  testId?: string;
  panelClassName?: string;
  children: React.ReactNode;
}) {
  const [rendered, setRendered] = useState(open);
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    if (open) {
      setRendered(true);
      setVisible(false);
      let raf2 = 0;
      const raf1 = window.requestAnimationFrame(() => {
        raf2 = window.requestAnimationFrame(() => setVisible(true));
      });
      return () => {
        window.cancelAnimationFrame(raf1);
        window.cancelAnimationFrame(raf2);
      };
    }
    setVisible(false);
    const timer = window.setTimeout(() => setRendered(false), 430);
    return () => window.clearTimeout(timer);
  }, [open]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!rendered) return null;

  const isSheet = variant === "sheet";
  const panelTransform = isSheet
    ? visible
      ? "translate3d(0, 0, 0)"
      : "translate3d(0, 100%, 0)"
    : visible
      ? "translate3d(0, 0, 0) scale(1)"
      : "translate3d(0, 18px, 0) scale(0.96)";

  return (
    <div
      className={`fixed inset-0 z-50 flex bg-black/60 backdrop-blur-[3px] transition-opacity duration-[380ms] ease-[cubic-bezier(0.22,1,0.36,1)] ${
        isSheet ? "items-end justify-center p-0 sm:px-4" : "items-center justify-center p-4"
      } ${visible ? "opacity-100" : "opacity-0"}`}
      role="dialog"
      aria-modal="true"
      aria-label={ariaLabel}
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div
        data-testid={testId}
        data-variant={variant}
        style={{ transform: panelTransform }}
        className={`relative w-full ${maxWidth} text-[var(--ink)] will-change-transform ${
          isSheet
            ? `flex max-h-[86dvh] flex-col overflow-hidden rounded-t-[20px] rounded-b-none border-x-2 border-t-2 border-b-0 border-[var(--kw-line)] bg-[var(--card)] shadow-[0_-12px_40px_-8px_rgba(0,0,0,0.65)] transition-[transform,opacity] duration-[420ms] ease-[cubic-bezier(0.22,1,0.36,1)] ${
                visible ? "opacity-100" : "opacity-95"
              }`
            : `rounded-[var(--radius)] border-2 border-[var(--kw-line)] bg-[var(--card)] p-5 shadow-[6px_6px_0_0_var(--kw-ink-shadow)] dark:shadow-[0_14px_40px_-8px_rgba(0,0,0,0.65)] transition-[transform,opacity] duration-[340ms] ease-[cubic-bezier(0.22,1,0.36,1)] ${
                visible ? "opacity-100" : "opacity-0"
              }`
        } ${panelClassName}`}
      >
        {children}
      </div>
    </div>
  );
}

/**
 * Hộp thoại xác nhận phán quyết cho phép người chơi chọn một nghi phạm là `innocent` hoặc `criminal`.
 *
 * @param props Thông tin nghi phạm, trạng thái bận và callback gửi phán quyết.
 * @returns Hộp thoại phán quyết được bọc trong `ModalShell`.
 */
export function VerdictDialog({
  open,
  name,
  gender,
  code,
  profession,
  locale,
  msg,
  busy,
  onDecide,
  onClose,
}: {
  open: boolean;
  name: string;
  gender: Gender;
  code: string;
  profession: string;
  locale: Locale;
  msg: Messages;
  busy: boolean;
  onDecide: (verdict: Trait) => void;
  onClose: () => void;
}) {
  return (
    <ModalShell open={open} onClose={onClose} ariaLabel={msg.verdictModal.title}>
      <div className="flex flex-col items-center text-center">
        <PersonAvatar name={name} gender={gender} className="h-14 w-14" />
        <p className="mt-2 font-mono text-[11px] font-bold tracking-wider text-[var(--ink2)]">
          {code} · {translateProfession(profession, locale).toUpperCase()}
        </p>
        <h2 className="mt-1 font-serif text-xl font-bold text-[var(--ink)]">
          {name}
        </h2>
        <p className="mt-1 font-sans text-sm font-bold text-[var(--ink)]">
          {msg.verdictModal.title}
        </p>
        <p className="mt-1.5 max-w-[30ch] text-[12.5px] leading-relaxed text-[var(--ink2)]">
          {msg.verdictModal.desc}
        </p>

        <div className="mt-5 grid w-full grid-cols-2 gap-2.5">
          <button
            type="button"
            disabled={busy}
            data-testid="verdict-innocent"
            onClick={() => onDecide("innocent")}
            className="cursor-pointer rounded-[10px] border-2 border-[var(--kw-mint-shadow)] bg-[color-mix(in_srgb,var(--kw-mint)_20%,var(--card))] py-2.5 text-sm font-bold text-[var(--ink)] shadow-[2px_2px_0_0_var(--kw-mint-shadow)] transition-transform duration-200 active:translate-x-[2px] active:translate-y-[2px] active:shadow-none hover:brightness-110 disabled:opacity-50"
          >
            {msg.verdictModal.innocent}
          </button>
          <button
            type="button"
            disabled={busy}
            data-testid="verdict-criminal"
            onClick={() => onDecide("criminal")}
            className="cursor-pointer rounded-[10px] border-2 border-[var(--kw-criminal-shadow)] bg-[color-mix(in_srgb,var(--kw-criminal)_22%,var(--card))] py-2.5 text-sm font-bold text-[var(--ink)] shadow-[2px_2px_0_0_var(--kw-criminal-shadow)] transition-transform duration-200 active:translate-x-[2px] active:translate-y-[2px] active:shadow-none hover:brightness-110 disabled:opacity-50"
          >
            {msg.verdictModal.criminal}
          </button>
        </div>

        <button
          type="button"
          onClick={onClose}
          className="mt-3 cursor-pointer text-xs font-bold text-[var(--ink2)] hover:text-[var(--ink)]"
        >
          {msg.verdictModal.cancel}
        </button>
      </div>
    </ModalShell>
  );
}

/**
 * Hộp thoại thông báo khi phán quyết không được chấp nhận (bị bác bỏ logic hoặc chưa đủ cơ sở chứng minh),
 * kèm nút chia sẻ liên kết bàn chơi hiện tại.
 *
 * @param props Lý do từ chối, tên nghi phạm, phán quyết đã chọn và callback chia sẻ/đóng.
 * @returns Hộp thoại giải thích lỗi suy luận.
 */
export function RejectionDialog({
  open,
  reason,
  name,
  verdict,
  locale,
  msg,
  onShare,
  onClose,
}: {
  open: boolean;
  reason: "not-provable" | "ruled-out";
  name: string;
  verdict: Trait;
  locale: Locale;
  msg: Messages;
  onShare: () => Promise<boolean>;
  onClose: () => void;
}) {
  const [copied, setCopied] = useState(false);
  useEffect(() => {
    if (!open) setCopied(false);
  }, [open]);

  const isWrong = reason === "ruled-out";
  const opposite: Trait = verdict === "criminal" ? "innocent" : "criminal";
  const verdictVi = verdict === "criminal" ? "tội phạm" : "người vô tội";
  const oppositeVi = opposite === "criminal" ? "tội phạm" : "người vô tội";

  const handleLocalShare = async () => {
    const ok = await onShare();
    if (ok) {
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    }
  };

  return (
    <ModalShell
      open={open}
      onClose={onClose}
      ariaLabel={
        isWrong
          ? msg.rejectionModal.wrongTitle
          : msg.rejectionModal.notPossibleTitle
      }
    >
      <div className="flex flex-col items-center text-center">
        <div
          className={`flex h-11 w-11 items-center justify-center rounded-full border-2 ${
            isWrong
              ? "border-[var(--kw-criminal-shadow)] bg-[color-mix(in_srgb,var(--kw-criminal)_15%,var(--card))] text-[var(--kw-criminal-shadow)]"
              : "border-[var(--kw-honey)] bg-[color-mix(in_srgb,var(--kw-honey)_15%,var(--card))] text-[var(--kw-honey)]"
          }`}
        >
          {isWrong ? <Ban className="h-5 w-5" /> : <AlertTriangle className="h-5 w-5" />}
        </div>

        <h2 className="mt-3 font-sans text-base font-bold text-[var(--ink)]">
          {isWrong
            ? msg.rejectionModal.wrongTitle
            : msg.rejectionModal.notPossibleTitle}
        </h2>

        <p
          data-testid="rejection-body"
          className="mt-2 max-w-[33ch] text-[13px] leading-relaxed text-[var(--ink2)]"
        >
          {locale === "vi" ? (
            isWrong ? (
              <>
                Các lời khai đã mở bác bỏ khả năng{" "}
                <strong className="font-bold text-[var(--ink)]">{name}</strong> là{" "}
                <strong className="font-bold text-[var(--ink)]">{verdictVi}</strong>{" "}
                — hãy đọc kỹ lại manh mối theo một góc nhìn khác.
              </>
            ) : (
              <>
                Các lời khai đã mở chưa đủ để chứng minh{" "}
                <strong className="font-bold text-[var(--ink)]">{name}</strong> là{" "}
                <strong className="font-bold text-[var(--ink)]">{verdictVi}</strong>{" "}
                — vẫn tồn tại kịch bản hợp lệ mà {name} là{" "}
                <strong className="font-bold text-[var(--ink)]">{oppositeVi}</strong>.
                Hãy mở thêm manh mối khác hoặc dùng Gợi ý.
              </>
            )
          ) : isWrong ? (
            <>
              The statements you&apos;ve unlocked rule out{" "}
              <strong className="font-bold text-[var(--ink)]">{name}</strong> being{" "}
              <strong className="font-bold text-[var(--ink)]">{verdict}</strong> —
              read them again and take another angle.
            </>
          ) : (
            <>
              You can&apos;t prove{" "}
              <strong className="font-bold text-[var(--ink)]">{name}</strong> is{" "}
              <strong className="font-bold text-[var(--ink)]">{verdict}</strong>{" "}
              from the statements you&apos;ve unlocked yet — there&apos;s still a
              consistent case where {name} is{" "}
              <strong className="font-bold text-[var(--ink)]">{opposite}</strong>.
              Unlock more testimony first, or lean on a hint.
            </>
          )}
        </p>

        <div className="mt-5 grid w-full grid-cols-2 gap-2.5">
          <button
            type="button"
            data-testid="rejection-share-btn"
            onClick={() => void handleLocalShare()}
            className="inline-flex cursor-pointer items-center justify-center gap-1.5 rounded-[10px] border-2 border-[var(--kw-line)] bg-[var(--paper)] py-2 text-xs font-bold text-[var(--ink)] transition-colors hover:brightness-95"
          >
            {copied ? (
              <Check className="h-3.5 w-3.5 text-[var(--kw-mint-shadow)]" />
            ) : (
              <Share2 className="h-3.5 w-3.5" />
            )}
            <span>{copied ? msg.actions.copied : msg.rejectionModal.share}</span>
          </button>
          <button
            type="button"
            data-testid="rejection-keep-looking"
            onClick={onClose}
            className="cursor-pointer rounded-[10px] border-2 border-[var(--kw-coral-shadow)] bg-[var(--kw-coral)] py-2 text-xs font-bold text-[var(--on-coral)] shadow-[2px_2px_0_0_var(--kw-coral-shadow)] transition-colors hover:brightness-95"
          >
            {msg.rejectionModal.keepLooking}
          </button>
        </div>
      </div>
    </ModalShell>
  );
}

/**
 * Hộp thoại tạm dừng ván chơi, che lưới và hiển thị thời gian đã trôi qua.
 *
 * @param props Trạng thái mở, chuỗi thời gian đã định dạng, bộ chuỗi ngôn ngữ và callback tiếp tục.
 * @returns Hộp thoại tạm dừng.
 */
export function PauseModal({
  open,
  elapsedFormatted,
  msg,
  onResume,
}: {
  open: boolean;
  elapsedFormatted: string;
  msg: Messages;
  onResume: () => void;
}) {
  return (
    <ModalShell open={open} onClose={onResume} ariaLabel={msg.pauseModal.title}>
      <div className="flex flex-col items-center py-2 text-center">
        <div className="flex h-11 w-11 items-center justify-center rounded-full border-2 border-[var(--kw-line)] bg-[var(--paper)]">
          <Pause className="h-5 w-5 text-[var(--ink)]" />
        </div>
        <h2 className="mt-3 font-serif text-2xl font-bold text-[var(--ink)]">
          {msg.pauseModal.title}
        </h2>
        <p className="mt-1.5 text-[13px] text-[var(--ink2)]">
          {msg.pauseModal.subtitle(elapsedFormatted)}
        </p>
        <button
          type="button"
          onClick={onResume}
          className="mt-5 inline-flex cursor-pointer items-center gap-2 rounded-[10px] border-2 border-[var(--kw-coral-shadow)] bg-[var(--kw-coral)] px-6 py-2.5 text-sm font-bold text-[var(--on-coral)] shadow-[2px_2px_0_0_var(--kw-coral-shadow)] hover:brightness-95"
        >
          <Play className="h-4 w-4 fill-current" />
          {msg.pauseModal.resume}
        </button>
      </div>
    </ModalShell>
  );
}

/**
 * Hộp thoại hướng dẫn nhanh 3 bước cho người chơi mới làm quen với luật suy luận Griductive.
 *
 * @param props Trạng thái mở, bộ chuỗi ngôn ngữ và callback đóng/bắt đầu chơi.
 * @returns Hộp thoại hướng dẫn nhanh.
 */
export function TutorialModal({
  open,
  msg,
  onClose,
}: {
  open: boolean;
  msg: Messages;
  onClose: () => void;
}) {
  return (
    <ModalShell
      open={open}
      onClose={onClose}
      maxWidth="max-w-3xl"
      ariaLabel={msg.tutorialModal.title}
    >
      <button
        type="button"
        aria-label={msg.winModal.close}
        onClick={onClose}
        className="absolute top-3.5 right-3.5 cursor-pointer rounded-md p-1 text-[var(--ink2)] hover:text-[var(--ink)]"
      >
        <X className="h-4 w-4" />
      </button>

      <div className="text-center">
        <h2 className="font-serif text-3xl font-bold text-[var(--ink)]">
          {msg.tutorialModal.title}
        </h2>
        <p className="mt-1 text-xs font-bold tracking-wider uppercase text-[var(--ink2)]">
          {msg.tutorialModal.subtitle}
        </p>

        <div className="mt-5 grid gap-4 md:grid-cols-3">
          {/* Step 1 */}
          <div className="flex flex-col items-center rounded-xl border border-[var(--kw-line)] bg-[var(--paper)]/60 p-4">
            <div className="flex items-center gap-2.5">
              <div className="flex h-16 w-14 flex-col items-center justify-center rounded-lg border-2 border-[var(--kw-mint-shadow)] bg-[color-mix(in_srgb,var(--kw-mint)_15%,var(--card))]">
                <PersonAvatar name="Ada" gender="female" className="h-7 w-7" />
                <span className="mt-1 text-[10px] font-bold">Ada</span>
              </div>
              <div className="flex h-16 w-14 flex-col items-center justify-center rounded-lg border-2 border-[var(--kw-criminal-shadow)] bg-[color-mix(in_srgb,var(--kw-criminal)_20%,var(--card))]">
                <PersonAvatar name="Ivo" gender="male" className="h-7 w-7" />
                <span className="mt-1 text-[10px] font-bold">Ivo</span>
              </div>
            </div>
            <p className="mt-3 text-xs leading-relaxed text-[var(--ink2)]">
              {msg.tutorialModal.step1}
            </p>
          </div>

          {/* Step 2 */}
          <div className="flex flex-col items-center rounded-xl border border-[var(--kw-line)] bg-[var(--paper)]/60 p-4">
            <div className="flex items-center gap-2">
              <span className="rounded-lg border border-[var(--kw-line)] bg-[var(--card)] px-2.5 py-2 text-[10px] font-bold">
                No criminals in col C
              </span>
              <span className="text-xs text-[var(--ink2)]">→</span>
              <div className="flex h-16 w-14 flex-col items-center justify-center rounded-lg border-2 border-[var(--kw-mint-shadow)] bg-[color-mix(in_srgb,var(--kw-mint)_15%,var(--card))]">
                <PersonAvatar name="Isla" gender="female" className="h-7 w-7" />
                <span className="mt-1 text-[10px] font-bold">Isla</span>
              </div>
            </div>
            <p className="mt-3 text-xs leading-relaxed text-[var(--ink2)]">
              {msg.tutorialModal.step2}
            </p>
          </div>

          {/* Step 3 */}
          <div className="flex flex-col items-center rounded-xl border border-[var(--kw-line)] bg-[var(--paper)]/60 p-4">
            <div className="flex items-center gap-2">
              <div className="flex h-16 w-14 flex-col items-center justify-center rounded-lg border border-[var(--kw-line)] bg-[var(--card)]">
                <PersonAvatar name="Dev" gender="male" className="h-7 w-7" />
                <span className="mt-1 text-[10px] font-bold">Dev</span>
              </div>
              <span className="text-xs text-[var(--ink2)]">→</span>
              <div className="flex h-16 w-14 flex-col items-center justify-center rounded-lg border-2 border-[var(--kw-mint-shadow)] bg-[color-mix(in_srgb,var(--kw-mint)_15%,var(--card))] px-1">
                <span className="text-[9px] font-bold">Dev</span>
                <span className="mt-0.5 text-[8px] leading-tight text-[var(--ink2)]">
                  1 criminal in row 2
                </span>
              </div>
            </div>
            <p className="mt-3 text-xs leading-relaxed text-[var(--ink2)]">
              {msg.tutorialModal.step3}
            </p>
          </div>
        </div>

        <div className="mt-5 flex items-center justify-center gap-3">
          <button
            type="button"
            onClick={onClose}
            className="cursor-pointer rounded-[10px] border-2 border-[var(--kw-line)] bg-[var(--paper)] px-5 py-2 text-xs font-bold text-[var(--ink)] hover:brightness-95"
          >
            {msg.tutorialModal.skip}
          </button>
          <button
            type="button"
            onClick={onClose}
            className="inline-flex cursor-pointer items-center gap-1.5 rounded-[10px] border-2 border-[var(--kw-coral-shadow)] bg-[var(--kw-coral)] px-5 py-2 text-xs font-bold text-[var(--on-coral)] shadow-[2px_2px_0_0_var(--kw-coral-shadow)] hover:brightness-95"
          >
            <Sparkles className="h-3.5 w-3.5" />
            {msg.tutorialModal.start}
          </button>
        </div>
      </div>
    </ModalShell>
  );
}

// Dữ liệu lưới minh họa mini cho phần chú giải màu Spotlight trong bảng hướng dẫn cách chơi.
const MINI_SPOTLIGHT_GRID: Array<{
  name: string;
  gender: Gender;
  code: string;
  rings?: string[];
  faded?: boolean;
}> = [
  { name: "Emery", gender: "female", code: "A1", rings: ["var(--kw-hl-amber)"] },
  {
    name: "Ben",
    gender: "male",
    code: "B1",
    rings: ["var(--kw-hl-blue)", "var(--kw-hl-violet)"],
  },
  { name: "Cate", gender: "female", code: "C1", rings: ["var(--kw-hl-violet)"] },
  { name: "Dala", gender: "female", code: "D1", rings: ["var(--kw-hl-violet)"] },
  { name: "Evan", gender: "male", code: "A2", faded: true },
  { name: "Fiona", gender: "female", code: "B2", faded: true },
  { name: "Gus", gender: "male", code: "C2", faded: true },
  { name: "Hana", gender: "female", code: "D2", faded: true },
];

/**
 * Bottom sheet hướng dẫn chi tiết cách chơi, giải thích vòng lặp lật thẻ, hệ màu Spotlight,
 * từ điển thuật ngữ manh mối, quy tắc cốt lõi và ví dụ suy luận nhanh.
 *
 * @param props Trạng thái mở, ngôn ngữ, bộ chuỗi `Messages` và callback xem lại tutorial/đóng.
 * @returns Bottom sheet hướng dẫn chi tiết.
 */
export function HowToPlayModal({
  open,
  locale,
  msg,
  onReplayTutorial,
  onClose,
}: {
  open: boolean;
  locale: Locale;
  msg: Messages;
  onReplayTutorial: () => void;
  onClose: () => void;
}) {
  const ht = msg.howToModal;
  const legendColorMap = {
    amber: "var(--kw-hl-amber)",
    blue: "var(--kw-hl-blue)",
    violet: "var(--kw-hl-violet)",
  } as const;

  return (
    <ModalShell
      open={open}
      onClose={onClose}
      variant="sheet"
      testId="how-to-sheet"
      maxWidth="max-w-xl"
      ariaLabel={ht.title}
    >
      {/* Top drag handle + sticky header */}
      <div className="shrink-0 border-b border-[var(--hair)] px-5 pt-2.5 pb-3.5">
        <div
          aria-hidden="true"
          className="mx-auto mb-2.5 h-1 w-10 rounded-full bg-[var(--kw-line)]"
        />
        <div className="flex items-center justify-between">
          <h2 className="flex items-center gap-2 font-serif text-xl font-bold">
            <HelpCircle className="h-5 w-5 text-[var(--kw-coral)]" />
            {ht.title}
          </h2>
          <button
            type="button"
            aria-label={msg.winModal.close}
            onClick={onClose}
            className="cursor-pointer rounded-md p-1 text-[var(--ink2)] transition-colors hover:text-[var(--ink)]"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      </div>

      {/* Scrollable Knotwise-style guide content */}
      <div className="flex-1 space-y-6 overflow-y-auto px-5 py-4 text-[13px] leading-relaxed">
        <button
          type="button"
          onClick={() => {
            onClose();
            onReplayTutorial();
          }}
          className="flex w-full cursor-pointer items-center justify-center gap-2 rounded-xl border-2 border-[var(--kw-coral-shadow)] bg-[color-mix(in_srgb,var(--kw-coral)_16%,var(--card))] py-2.5 text-xs font-bold text-[var(--ink)] transition-colors hover:brightness-105"
        >
          <RotateCcw className="h-3.5 w-3.5 text-[var(--kw-coral)]" />
          {ht.replayTutorial}
        </button>

        {/* Intro Lead Box */}
        <div className="rounded-xl border border-[var(--kw-line)] bg-[var(--paper)]/60 px-4 py-3 text-[13px] text-[var(--ink)]">
          {ht.introBeforeCriminal}
          <strong className="font-bold text-[var(--kw-criminal-shadow)]">
            {ht.criminalWord}
          </strong>
          {ht.introBetween}
          <strong className="font-bold text-[var(--kw-mint-shadow)]">
            {ht.innocentWord}
          </strong>
          {ht.introAfter}
        </div>

        {/* SECTION 1: THE LOOP */}
        <section className="space-y-3">
          <p className="font-mono text-[10px] font-bold tracking-[0.14em] uppercase text-[var(--ink2)]">
            {ht.loopSectionLabel}
          </p>
          <h3 className="font-serif text-lg font-bold text-[var(--ink)]">
            {ht.howItWorksTitle}
          </h3>
          <p className="text-[var(--ink2)]">{ht.howItWorksBody}</p>

          {/* Mini Flip Diagram */}
          <div className="rounded-xl border border-[var(--kw-line)] bg-[var(--paper)]/70 p-4">
            <div className="flex items-center justify-center gap-3 sm:gap-5">
              <div className="flex h-20 w-[70px] flex-col items-center justify-center rounded-[10px] border-2 border-[var(--kw-line)] bg-[var(--card)] p-1.5">
                <PersonAvatar name="Ada" gender="female" className="h-8 w-8" />
                <span className="mt-1 text-[11px] font-bold">Ada</span>
              </div>
              <ArrowRight className="h-4 w-4 text-[var(--ink2)]" />
              <div className="relative flex h-20 w-[78px] flex-col items-center justify-center rounded-[10px] border-2 border-[var(--kw-mint-shadow)] bg-[color-mix(in_srgb,var(--kw-mint)_18%,var(--card))] p-1.5 text-center">
                <span className="text-[10px] font-bold text-[var(--ink)]">Ada</span>
                <span className="mt-0.5 text-[9px] leading-tight text-[var(--ink2)]">
                  {locale === "vi" ? "2 tội phạm ở cột C" : "2 criminals in col C"}
                </span>
                <span className="absolute -bottom-1.5 -right-1.5 flex h-4 w-4 items-center justify-center rounded-full bg-[#46c988] text-[#0c2c1e]">
                  <Check className="h-2.5 w-2.5" strokeWidth={3} />
                </span>
              </div>
            </div>
            <p className="mt-3 text-center text-[11px] text-[var(--ink2)]">
              {ht.loopDiagramCaptionBefore}
              <strong className="text-[var(--kw-mint-shadow)]">{ht.innocentWord}</strong>
              {ht.loopDiagramCaptionMid}
              <strong className="text-[var(--kw-criminal-shadow)]">{ht.criminalWord}</strong>
              {ht.loopDiagramCaptionAfter}
            </p>
          </div>

          <ul className="space-y-2 text-xs text-[var(--ink2)]">
            <li className="flex items-start gap-2">
              <UserCheck className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--kw-mint-shadow)]" />
              <span>{ht.loopBullets.tap}</span>
            </li>
            <li className="flex items-start gap-2">
              <FileText className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--kw-hl-blue)]" />
              <span>{ht.loopBullets.spotlight}</span>
            </li>
            <li className="flex items-start gap-2">
              <Sparkles className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--kw-hl-amber)]" />
              <span>{ht.loopBullets.markHint}</span>
            </li>
          </ul>
        </section>

        {/* SECTION 2: CLUES & SPOTLIGHT COLOR LEGEND */}
        <section className="space-y-3 border-t border-[var(--hair)] pt-4">
          <p className="font-mono text-[10px] font-bold tracking-[0.14em] uppercase text-[var(--ink2)]">
            {ht.cluesSectionLabel}
          </p>
          <h3 className="font-serif text-lg font-bold text-[var(--ink)]">
            {ht.readStatementsTitle}
          </h3>
          <p className="text-[var(--ink2)]">{ht.readStatementsBody}</p>

          <div className="rounded-xl border border-[var(--kw-line)] bg-[var(--paper)]/70 p-3.5">
            <p className="mb-3 text-center text-xs">
              {ht.exampleCluePre}
              <span className="font-bold text-[var(--kw-hl-amber)]">
                {ht.exampleClueAnchor}
              </span>
              {ht.exampleClueMid}
              <span className="font-bold text-[var(--kw-hl-blue)]">
                {ht.exampleClueSubject}
              </span>
              {ht.exampleCluePost}
            </p>

            <div className="mx-auto grid max-w-[280px] grid-cols-4 gap-1.5">
              {MINI_SPOTLIGHT_GRID.map((c, idx) => {
                const bgRing =
                  c.rings && c.rings.length === 2
                    ? `linear-gradient(135deg, ${c.rings[0]} 0% 50%, ${c.rings[1]} 50% 100%)`
                    : undefined;
                return (
                  <div
                    key={c.code}
                    className={`relative flex aspect-square flex-col items-center justify-center rounded-lg border border-[var(--kw-line)] bg-[var(--card)] p-1 ${
                      c.faded ? "opacity-30" : "opacity-100"
                    }`}
                  >
                    {c.rings && c.rings.length > 0 && (
                      <span
                        aria-hidden="true"
                        className="pointer-events-none absolute inset-0 rounded-lg"
                        style={
                          bgRing
                            ? {
                                background: bgRing,
                                padding: "2px",
                                WebkitMask:
                                  "linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0)",
                                WebkitMaskComposite: "xor",
                                maskComposite: "exclude",
                              }
                            : { boxShadow: `inset 0 0 0 2px ${c.rings[0]}` }
                        }
                      />
                    )}
                    {idx === 0 && (
                      <span
                        aria-hidden="true"
                        className="absolute -top-1.5 -right-1.5 flex h-3.5 w-3.5 items-center justify-center rounded-full border border-[var(--ink)] bg-[var(--paper)] text-[var(--ink)]"
                      >
                        <Search className="h-2 w-2" />
                      </span>
                    )}
                    <PersonAvatar name={c.name} gender={c.gender} className="h-5 w-5" />
                    <span className="mt-0.5 text-[9px] font-bold">{c.name}</span>
                  </div>
                );
              })}
            </div>

            <div className="mt-3 space-y-1 border-t border-[var(--hair)] pt-2.5">
              {ht.colorLegend.map((item) => (
                <div key={item.role} className="flex items-center gap-2 text-[11px]">
                  <span
                    className="inline-block h-2.5 w-2.5 shrink-0 rounded-[3px]"
                    style={{ backgroundColor: legendColorMap[item.role] }}
                  />
                  <span className="text-[var(--ink2)]">{item.label}</span>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* SECTION 3: GLOSSARY */}
        <section className="space-y-3 border-t border-[var(--hair)] pt-4">
          <p className="font-mono text-[10px] font-bold tracking-[0.14em] uppercase text-[var(--ink2)]">
            {ht.glossarySectionLabel}
          </p>
          <h3 className="font-serif text-lg font-bold text-[var(--ink)]">
            {ht.wordingTitle}
          </h3>
          <p className="text-[var(--ink2)]">{ht.wordingLead}</p>

          <div className="space-y-4">
            {ht.wordingGroups.map((group) => (
              <div key={group.heading} className="space-y-2">
                <p className="font-mono text-[10px] font-bold tracking-widest uppercase text-[var(--ink2)]">
                  {group.heading}
                </p>
                <div className="space-y-1.5">
                  {group.items.map((item) => (
                    <div
                      key={item.term}
                      className="rounded-lg border border-[var(--kw-line)] bg-[var(--paper)]/55 px-3 py-2"
                    >
                      <p className="text-xs font-bold text-[var(--ink)]">{item.term}</p>
                      <p className="mt-0.5 text-xs text-[var(--ink2)]">{item.desc}</p>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* SECTION 4: GROUND RULES */}
        <section className="space-y-3 border-t border-[var(--hair)] pt-4">
          <p className="font-mono text-[10px] font-bold tracking-[0.14em] uppercase text-[var(--ink2)]">
            {ht.rulesSectionLabel}
          </p>
          <h3 className="font-serif text-lg font-bold text-[var(--ink)]">
            {ht.rulesTitle}
          </h3>
          <div className="space-y-2">
            {ht.rulesDetailed.map((rule, idx) => (
              <div
                key={rule.title}
                className="flex items-start gap-3 rounded-lg border border-[var(--kw-line)] bg-[var(--paper)]/50 p-3"
              >
                <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-[var(--kw-line)] font-mono text-[11px] font-bold text-[var(--ink)]">
                  {idx + 1}
                </span>
                <div>
                  <p className="text-xs font-bold text-[var(--ink)]">{rule.title}</p>
                  <p className="mt-0.5 text-xs text-[var(--ink2)]">{rule.desc}</p>
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* SECTION 5: MINI WALKTHROUGH + WIN CONDITION */}
        <section className="space-y-3 border-t border-[var(--hair)] pt-4">
          <p className="font-mono text-[10px] font-bold tracking-[0.14em] uppercase text-[var(--ink2)]">
            {ht.walkthroughSectionLabel}
          </p>
          <h3 className="font-serif text-base font-bold text-[var(--ink)]">
            {ht.walkthroughTitle}
          </h3>
          <div className="rounded-xl border border-[var(--kw-line)] bg-[var(--paper)]/65 p-3">
            <div className="grid grid-cols-4 gap-1.5 text-center font-mono text-[10px]">
              <div className="rounded-md border border-[var(--kw-mint-shadow)] bg-[color-mix(in_srgb,var(--kw-mint)_18%,var(--card))] py-1.5">
                <p className="font-bold">0 in col C</p>
                <p className="text-[9px] text-[var(--kw-mint-shadow)]">Hugo</p>
              </div>
              <div className="rounded-md border border-[var(--kw-mint-shadow)] bg-[color-mix(in_srgb,var(--kw-mint)_14%,var(--card))] py-1.5">
                <p className="font-bold">Cara/Finn/Isla</p>
                <p className="text-[9px] text-[var(--kw-mint-shadow)]">Innocent</p>
              </div>
              <div className="rounded-md border border-[var(--kw-criminal-shadow)] bg-[color-mix(in_srgb,var(--kw-criminal)_20%,var(--card))] py-1.5">
                <p className="font-bold">1 crim nbr</p>
                <p className="text-[9px] text-[var(--kw-criminal-shadow)]">Dev = Crim</p>
              </div>
              <div className="rounded-md border border-[var(--kw-mint-shadow)] bg-[color-mix(in_srgb,var(--kw-mint)_22%,var(--card))] py-1.5">
                <p className="font-bold">9 / 9</p>
                <p className="text-[9px] text-[var(--kw-mint-shadow)]">Solved</p>
              </div>
            </div>
            <p className="mt-2.5 text-xs text-[var(--ink2)]">{ht.walkthroughCaption}</p>
          </div>

          <div className="pt-1">
            <p className="font-mono text-[10px] font-bold tracking-[0.14em] uppercase text-[var(--ink2)]">
              {ht.winSectionLabel}
            </p>
            <h4 className="mt-1 font-serif text-base font-bold text-[var(--ink)]">
              {ht.winTitle}
            </h4>
            <p className="mt-1 text-xs text-[var(--ink2)]">{ht.winDesc}</p>
          </div>
        </section>
      </div>

      {/* Sticky Footer */}
      <div className="shrink-0 border-t border-[var(--hair)] bg-[var(--card)] px-5 py-3 flex justify-end">
        <button
          type="button"
          data-testid="how-to-got-it-btn"
          onClick={onClose}
          className="cursor-pointer rounded-[10px] border-2 border-[var(--kw-coral-shadow)] bg-[var(--kw-coral)] px-6 py-2 text-xs font-bold text-[var(--on-coral)] shadow-[2px_2px_0_0_var(--kw-coral-shadow)] transition-colors hover:brightness-95"
        >
          {ht.gotIt}
        </button>
      </div>
    </ModalShell>
  );
}

/**
 * Một hàng tùy chọn bật/tắt (switch) kèm biểu tượng, tiêu đề và mô tả dùng trong `SettingsModal`.
 *
 * @param props Biểu tượng, nhãn, mô tả, trạng thái `checked` và callback `onToggle`.
 * @returns Hàng cài đặt với nút công tắc hỗ trợ `role="switch"`.
 */
function ToggleRow({
  icon,
  label,
  desc,
  checked,
  onToggle,
}: {
  icon: React.ReactNode;
  label: string;
  desc: string;
  checked: boolean;
  onToggle: () => void;
}) {
  return (
    <div className="flex items-center justify-between gap-3 py-2.5">
      <div className="flex items-start gap-2.5">
        <span className="mt-0.5 text-[var(--ink2)]">{icon}</span>
        <div>
          <p className="text-sm font-bold text-[var(--ink)]">{label}</p>
          <p className="text-xs text-[var(--ink2)]">{desc}</p>
        </div>
      </div>
      <button
        type="button"
        role="switch"
        aria-checked={checked}
        aria-label={label}
        onClick={onToggle}
        className={`relative h-6 w-11 shrink-0 cursor-pointer rounded-full border border-[var(--kw-line)] transition-colors duration-300 ease-[cubic-bezier(0.22,1,0.36,1)] ${
          checked ? "bg-[var(--kw-mint)]" : "bg-[var(--paper)]"
        }`}
      >
        <span
          className={`block h-4 w-4 rounded-full bg-[var(--card)] shadow transition-transform duration-300 ease-[cubic-bezier(0.22,1,0.36,1)] ${
            checked ? "translate-x-5" : "translate-x-1"
          }`}
        />
      </button>
    </div>
  );
}

/**
 * Bảng cài đặt trò chơi cho phép bật/tắt đồng hồ, giao diện tối, âm thanh/rung,
 * chuyển đổi ngôn ngữ EN/VI, chia sẻ bàn chơi, xem thống kê và chơi lại từ đầu.
 *
 * @param props Các trạng thái tùy chọn hiện tại và tập callback điều khiển cài đặt.
 * @returns Bottom sheet cài đặt trò chơi.
 */
export function SettingsModal({
  open,
  msg,
  showTimer,
  darkTheme,
  haptics,
  locale,
  onToggleTimer,
  onToggleTheme,
  onToggleHaptics,
  onToggleLocale,
  onShare,
  onOpenStats,
  onRestart,
  onClose,
}: {
  open: boolean;
  msg: Messages;
  showTimer: boolean;
  darkTheme: boolean;
  haptics: boolean;
  locale: Locale;
  onToggleTimer: () => void;
  onToggleTheme: () => void;
  onToggleHaptics: () => void;
  onToggleLocale: () => void;
  onShare: () => Promise<boolean>;
  onOpenStats: () => void;
  onRestart: () => void;
  onClose: () => void;
}) {
  const [copied, setCopied] = useState(false);
  useEffect(() => {
    if (!open) setCopied(false);
  }, [open]);

  const handleSettingsShare = async () => {
    const ok = await onShare();
    if (ok) {
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    }
  };

  return (
    <ModalShell
      open={open}
      onClose={onClose}
      variant="sheet"
      testId="settings-sheet"
      maxWidth="max-w-md"
      ariaLabel={msg.settingsModal.title}
    >
      <div className="shrink-0 px-5 pt-2.5 pb-2">
        <div
          aria-hidden="true"
          className="mx-auto mb-2.5 h-1 w-10 rounded-full bg-[var(--kw-line)]"
        />
        <div className="flex items-center justify-between">
          <h2 className="font-serif text-xl font-bold">{msg.settingsModal.title}</h2>
          <button
            type="button"
            aria-label={msg.settingsModal.close}
            onClick={onClose}
            className="cursor-pointer rounded-md p-1 text-[var(--ink2)] hover:text-[var(--ink)]"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto px-5 pb-5">
        <p className="mt-2 font-mono text-[10.5px] font-bold tracking-widest text-[var(--ink2)]">
          {msg.settingsModal.display}
        </p>
        <div className="mt-1 divide-y divide-[var(--hair)]">
          <ToggleRow
            icon={<Clock className="h-4 w-4" />}
            label={msg.settingsModal.showTimer}
            desc={msg.settingsModal.showTimerDesc}
            checked={showTimer}
            onToggle={onToggleTimer}
          />
          <ToggleRow
            icon={<Moon className="h-4 w-4" />}
            label={msg.settingsModal.darkTheme}
            desc={msg.settingsModal.darkThemeDesc}
            checked={darkTheme}
            onToggle={onToggleTheme}
          />
          <ToggleRow
            icon={<Volume2 className="h-4 w-4" />}
            label={msg.settingsModal.haptics}
            desc={msg.settingsModal.hapticsDesc}
            checked={haptics}
            onToggle={onToggleHaptics}
          />
          <div className="flex items-center justify-between gap-3 py-2.5">
            <div className="flex items-start gap-2.5">
              <Globe className="mt-0.5 h-4 w-4 text-[var(--ink2)]" />
              <div>
                <p className="text-sm font-bold text-[var(--ink)]">
                  {msg.settingsModal.language}
                </p>
                <p className="text-xs text-[var(--ink2)]">
                  {msg.settingsModal.languageDesc}
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={onToggleLocale}
              className="cursor-pointer rounded-lg border-2 border-[var(--kw-line)] bg-[var(--paper)] px-3 py-1 font-mono text-xs font-bold text-[var(--ink)] hover:brightness-95"
            >
              {locale === "vi" ? "TIẾNG VIỆT" : "ENGLISH"}
            </button>
          </div>
        </div>

        <p className="mt-4 font-mono text-[10.5px] font-bold tracking-widest text-[var(--ink2)]">
          {msg.settingsModal.game}
        </p>
        <div className="mt-2 space-y-1.5">
          <button
            type="button"
            data-testid="settings-share-btn"
            onClick={() => void handleSettingsShare()}
            className="flex w-full cursor-pointer items-center gap-2.5 rounded-lg border border-[var(--kw-line)] bg-[var(--paper)]/50 px-3 py-2 text-left text-sm font-bold hover:bg-[var(--paper)]"
          >
            {copied ? (
              <Check className="h-4 w-4 text-[var(--kw-mint-shadow)]" />
            ) : (
              <Share2 className="h-4 w-4 text-[var(--ink2)]" />
            )}
            <span>
              {copied ? msg.actions.copied : msg.settingsModal.shareScenario}
            </span>
          </button>
          <button
            type="button"
            onClick={() => {
              onClose();
              onOpenStats();
            }}
            className="flex w-full cursor-pointer items-center gap-2.5 rounded-lg border border-[var(--kw-line)] bg-[var(--paper)]/50 px-3 py-2 text-left text-sm font-bold hover:bg-[var(--paper)]"
          >
            <BarChart3 className="h-4 w-4 text-[var(--ink2)]" />
            {msg.settingsModal.yourStats}
          </button>
          <button
            type="button"
            onClick={() => {
              onClose();
              onRestart();
            }}
            className="flex w-full cursor-pointer items-center gap-2.5 rounded-lg border border-[var(--kw-criminal-shadow)]/60 bg-[color-mix(in_srgb,var(--kw-criminal)_10%,var(--card))] px-3 py-2 text-left text-sm font-bold text-[var(--kw-criminal-shadow)] hover:brightness-110"
          >
            <RotateCcw className="h-4 w-4" />
            {msg.settingsModal.startAgain}
          </button>
        </div>
      </div>
    </ModalShell>
  );
}

// Dữ liệu thống kê thành tích của người chơi được lưu trữ cục bộ.
export interface PlayerStats {
  // Tổng số màn chơi đã giải xong.
  solved: number;
  // Chuỗi thắng liên tiếp không mắc lỗi sai.
  streak: number;
  // Số màn hoàn thành mà không dùng bất kỳ gợi ý nào.
  noHintClears: number;
  // Thời gian hoàn thành nhanh nhất (tính bằng giây) theo từng cấp độ lưới.
  bestTimeSec: Partial<Record<LevelId, number>>;
  // Số màn đã giải xong theo từng cấp độ lưới.
  solvedByLevel: Record<LevelId, number>;
}

/**
 * Định dạng số giây thành chuỗi đồng hồ `MM:SS`.
 *
 * @param sec Tổng số giây cần định dạng.
 * @returns Chuỗi thời gian có đủ 2 chữ số cho phút và giây.
 */
function formatSec(sec: number): string {
  const m = Math.floor(sec / 60);
  const s = sec % 60;
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}

/**
 * Bảng hiển thị thống kê thành tích tổng quan và chi tiết theo từng kích thước lưới.
 *
 * @param props Trạng thái mở, bộ chuỗi ngôn ngữ, mã ngôn ngữ, dữ liệu `PlayerStats` và callback đóng.
 * @returns Bottom sheet thống kê thành tích.
 */
export function StatsModal({
  open,
  msg,
  locale,
  stats,
  onClose,
}: {
  open: boolean;
  msg: Messages;
  locale: Locale;
  stats: PlayerStats;
  onClose: () => void;
}) {
  const levels: LevelId[] = ["3x3", "3x4", "4x4", "5x5"];
  const overallBest = Object.values(stats.bestTimeSec).reduce<number | null>(
    (acc, v) => (v === undefined ? acc : acc === null ? v : Math.min(acc, v)),
    null
  );

  return (
    <ModalShell
      open={open}
      onClose={onClose}
      variant="sheet"
      testId="stats-sheet"
      maxWidth="max-w-md"
      ariaLabel={msg.statsModal.title}
    >
      <div className="shrink-0 px-5 pt-2.5 pb-2">
        <div
          aria-hidden="true"
          className="mx-auto mb-2.5 h-1 w-10 rounded-full bg-[var(--kw-line)]"
        />
        <div className="flex items-center justify-between">
          <h2 className="flex items-center gap-2 font-serif text-xl font-bold">
            <BarChart3 className="h-5 w-5 text-[var(--kw-coral)]" />
            {msg.statsModal.title}
          </h2>
          <button
            type="button"
            aria-label={msg.statsModal.close}
            onClick={onClose}
            className="cursor-pointer rounded-md p-1 text-[var(--ink2)] hover:text-[var(--ink)]"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto px-5 pb-5">
        <div className="mt-2 grid grid-cols-4 gap-2 text-center">
          {[
            { label: msg.statsModal.solved, value: String(stats.solved) },
            { label: msg.statsModal.streak, value: String(stats.streak) },
            {
              label: msg.statsModal.noHintClears,
              value: String(stats.noHintClears),
            },
            {
              label: msg.statsModal.bestTime,
              value: overallBest !== null ? formatSec(overallBest) : msg.statsModal.noneYet,
            },
          ].map((item) => (
            <div
              key={item.label}
              className="rounded-lg border border-[var(--kw-line)] bg-[var(--paper)]/60 px-2 py-2.5"
            >
              <p className="font-mono text-lg font-bold text-[var(--ink)]">
                {item.value}
              </p>
              <p className="mt-0.5 text-[10px] font-bold text-[var(--ink2)]">
                {item.label}
              </p>
            </div>
          ))}
        </div>

        <p className="mt-4 font-mono text-[10.5px] font-bold tracking-wider uppercase text-[var(--ink2)]">
          {msg.statsModal.byLevel}
        </p>
        <div className="mt-2 space-y-1.5">
          {levels.map((lv) => (
            <div
              key={lv}
              className="flex items-center justify-between rounded-lg border border-[var(--kw-line)] bg-[var(--paper)]/40 px-3 py-1.5 text-xs"
            >
              <span className="font-bold">{LEVEL_LABELS[lv][locale]}</span>
              <span className="font-mono text-[var(--ink2)]">
                {stats.solvedByLevel[lv] ?? 0} ·{" "}
                {stats.bestTimeSec[lv] !== undefined
                  ? formatSec(stats.bestTimeSec[lv]!)
                  : msg.statsModal.noneYet}
              </span>
            </div>
          ))}
        </div>
      </div>
    </ModalShell>
  );
}

/**
 * Hộp thoại chúc mừng khi người chơi hoàn thành toàn bộ bàn chơi,
 * hiển thị thời gian, số lỗi sai, số gợi ý đã dùng cùng tùy chọn chơi màn mới hoặc nâng cấp kích thước.
 *
 * @param props Thống kê ván vừa thắng, cờ có cấp độ tiếp theo và các callback điều hướng.
 * @returns Hộp thoại chiến thắng.
 */
export function WinModal({
  open,
  msg,
  elapsedFormatted,
  mistakes,
  hintsUsed,
  hasNextLevel,
  onNewGrid,
  onNextLevel,
  onClose,
}: {
  open: boolean;
  msg: Messages;
  elapsedFormatted: string;
  mistakes: number;
  hintsUsed: number;
  hasNextLevel: boolean;
  onNewGrid: () => void;
  onNextLevel: () => void;
  onClose: () => void;
}) {
  return (
    <ModalShell
      open={open}
      onClose={onClose}
      testId="win-modal"
      maxWidth="max-w-sm"
      ariaLabel={msg.winModal.title}
    >
      <button
        type="button"
        aria-label={msg.winModal.close}
        onClick={onClose}
        className="absolute top-3.5 right-3.5 cursor-pointer rounded-md p-1 text-[var(--ink2)] hover:text-[var(--ink)]"
      >
        <X className="h-4 w-4" />
      </button>
      <div className="flex flex-col items-center text-center">
        <div className="flex h-12 w-12 items-center justify-center rounded-full border-2 border-[var(--kw-mint-shadow)] bg-[color-mix(in_srgb,var(--kw-mint)_20%,var(--card))] text-[var(--kw-mint-shadow)]">
          <Check className="h-6 w-6" />
        </div>
        <h2 className="mt-3 font-serif text-2xl font-bold text-[var(--ink)]">
          {msg.winModal.title}
        </h2>
        <p className="mt-1 text-xs text-[var(--ink2)]">{msg.winModal.subtitle}</p>

        <div className="mt-4 grid w-full grid-cols-3 gap-2">
          <div className="rounded-lg border border-[var(--kw-line)] bg-[var(--paper)]/60 py-2">
            <p className="font-mono text-base font-bold">{elapsedFormatted}</p>
            <p className="text-[10px] font-bold text-[var(--ink2)]">
              {msg.winModal.time}
            </p>
          </div>
          <div className="rounded-lg border border-[var(--kw-line)] bg-[var(--paper)]/60 py-2">
            <p className="font-mono text-base font-bold">{mistakes}</p>
            <p className="text-[10px] font-bold text-[var(--ink2)]">
              {msg.winModal.mistakes}
            </p>
          </div>
          <div className="rounded-lg border border-[var(--kw-line)] bg-[var(--paper)]/60 py-2">
            <p className="font-mono text-base font-bold">{hintsUsed}</p>
            <p className="text-[10px] font-bold text-[var(--ink2)]">
              {msg.winModal.hints}
            </p>
          </div>
        </div>

        <div className="mt-5 grid w-full grid-cols-2 gap-2">
          <button
            type="button"
            onClick={onNewGrid}
            className="cursor-pointer rounded-[10px] border-2 border-[var(--kw-coral-shadow)] bg-[var(--kw-coral)] py-2 text-xs font-bold text-[var(--on-coral)] shadow-[2px_2px_0_0_var(--kw-coral-shadow)] hover:brightness-95"
          >
            {msg.winModal.playAnother}
          </button>
          {hasNextLevel ? (
            <button
              type="button"
              onClick={onNextLevel}
              className="cursor-pointer rounded-[10px] border-2 border-[var(--kw-mint-shadow)] bg-[color-mix(in_srgb,var(--kw-mint)_20%,var(--card))] py-2 text-xs font-bold text-[var(--ink)] hover:brightness-110"
            >
              {msg.winModal.nextLevel}
            </button>
          ) : (
            <button
              type="button"
              onClick={onClose}
              className="cursor-pointer rounded-[10px] border-2 border-[var(--kw-line)] bg-[var(--paper)] py-2 text-xs font-bold"
            >
              {msg.winModal.close}
            </button>
          )}
        </div>
      </div>
    </ModalShell>
  );
}
