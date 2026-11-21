"use client";

/**
 * Component và hàm tiện ích sinh ảnh đại diện SVG hoạt hình (DiceBear `toonHead`)
 * xác định theo tên và giới tính nhân vật, có cache Data URI.
 */
import { createAvatar } from "@dicebear/core";
import { toonHead } from "@dicebear/collection";
import type { Gender } from "@/engine/types";

// Tập các cặp biểu cảm mắt–miệng thân thiện được ưu tiên khi chọn seed ảnh đại diện.
const PREFERRED_EXPRESSIONS = new Set([
  "happy:laugh",
  "happy:smile",
  "humble:smile",
  "wide:smile",
]);

// Cache ánh xạ khóa `<gender>:<name>` sang chuỗi `data:image/svg+xml` đã mã hóa.
const svgUriCache = new Map<string, string>();

/**
 * Sinh (hoặc lấy từ cache) chuỗi Data URI SVG cho ảnh đại diện của một nhân vật.
 *
 * @param name Tên nhân vật dùng làm hạt giống tạo khuôn mặt.
 * @param gender Giới tính nhân vật để tùy chỉnh kiểu tóc và râu.
 * @returns Chuỗi `data:image/svg+xml;utf8,...` sẵn sàng gán vào thuộc tính `src` của `<img>`.
 */
export function getPersonAvatarDataUri(name: string, gender?: Gender): string {
  const key = `${gender ?? "neutral"}:${name}`;
  const cached = svgUriCache.get(key);
  if (cached) return cached;

  const opts = {
    eyes: ["happy", "wide", "humble"],
    mouth: ["laugh", "smile"],
    eyebrows: ["raised", "happy", "neutral"],
    hair:
      gender === "female"
        ? ["sideComed", "bun"]
        : ["sideComed", "undercut", "spiky"],
    rearHair: ["longStraight", "longWavy", "shoulderHigh", "neckHigh"],
    rearHairProbability: gender === "female" ? 75 : 0,
    beard: ["fullBeard", "chin", "chinMoustache"],
    beardProbability: gender === "male" ? 18 : 0,
  };

  let fallbackSvg = "";
  for (let i = 0; i < 8; i++) {
    const seed = i === 0 ? name : `${name}:${gender ?? "neutral"}:face-${i}`;
    const avatar = createAvatar(toonHead, {
      seed,
      ...opts,
    } as Record<string, unknown>).toJson();
    if (!fallbackSvg) fallbackSvg = avatar.svg;
    const eyes = typeof avatar.extra.eyes === "string" ? avatar.extra.eyes : "";
    const mouth =
      typeof avatar.extra.mouth === "string" ? avatar.extra.mouth : "";
    if (PREFERRED_EXPRESSIONS.has(`${eyes}:${mouth}`)) {
      fallbackSvg = avatar.svg;
      break;
    }
  }

  const uri = `data:image/svg+xml;utf8,${encodeURIComponent(fallbackSvg)}`;
  svgUriCache.set(key, uri);
  return uri;
}

/**
 * Component hiển thị ảnh đại diện hình tròn của một nghi phạm.
 *
 * @param props Thuộc tính component.
 * @param props.name Tên nhân vật.
 * @param props.gender Giới tính nhân vật (tùy chọn).
 * @param props.className Lớp CSS bổ sung điều chỉnh kích thước hoặc bố cục.
 * @returns Thẻ bao tròn chứa hình ảnh SVG của nhân vật.
 */
export function PersonAvatar({
  name,
  gender,
  className = "",
}: {
  name: string;
  gender?: Gender;
  className?: string;
}) {
  const src = getPersonAvatarDataUri(name, gender);
  return (
    <span
      className={`inline-flex items-center justify-center overflow-hidden rounded-full ${className}`}
      aria-hidden="true"
    >
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        src={src}
        alt=""
        draggable={false}
        className="block h-full w-full select-none"
      />
    </span>
  );
}
