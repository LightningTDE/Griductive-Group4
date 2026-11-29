/**
 * Route Handler phục vụ các tệp tài nguyên SVG tĩnh của ứng dụng.
 * Chỉ cho phép truy cập danh sách tệp trong danh sách trắng và thiết lập cache bất biến.
 */
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";

// Cấu hình Next.js buộc xuất tĩnh (static export) cho route tài nguyên.
export const dynamic = "force-static";

// Tập hợp tên tệp SVG được phép phục vụ qua endpoint này.
const ALLOWED = new Set(["icon.svg", "lightning.svg"]);

/**
 * Khai báo danh sách tham số tĩnh cần sinh trước khi build.
 *
 * @returns Danh sách đối tượng tham số `{ name }` tương ứng từng tệp SVG hợp lệ.
 */
export function generateStaticParams() {
  return [{ name: "icon.svg" }, { name: "lightning.svg" }];
}

/**
 * Tìm đường dẫn tuyệt đối của tệp tài nguyên trong thư mục `resources/assets`.
 *
 * @param name Tên tệp tài nguyên cần tìm.
 * @returns Đường dẫn đầy đủ nếu tệp tồn tại, ngược lại trả về `null`.
 */
function resolveAssetPath(name: string): string | null {
  const candidates = [
    path.resolve(process.cwd(), "..", "resources", "assets", name),
    path.resolve(process.cwd(), "resources", "assets", name),
  ];
  for (const candidate of candidates) {
    if (existsSync(/*turbopackIgnore: true*/ candidate)) {
      return candidate;
    }
  }
  return null;
}

/**
 * Xử lý yêu cầu HTTP GET để trả về nội dung SVG tương ứng với tham số `name`.
 *
 * @param _request Đối tượng HTTP Request đến.
 * @param context Ngữ cảnh route chứa Promise tham số động `name`.
 * @returns Phản hồi HTTP chứa nội dung SVG hoặc mã lỗi 404 nếu không hợp lệ/không tồn tại.
 */
export async function GET(
  _request: Request,
  context: { params: Promise<{ name: string }> }
) {
  const { name } = await context.params;
  if (!ALLOWED.has(name)) {
    return new Response("Not Found", { status: 404 });
  }
  const assetPath = resolveAssetPath(name);
  if (!assetPath) {
    return new Response("Asset Not Found", { status: 404 });
  }
  const svg = readFileSync(/*turbopackIgnore: true*/ assetPath, "utf-8");
  return new Response(svg, {
    headers: {
      "Content-Type": "image/svg+xml; charset=utf-8",
      "Cache-Control": "public, max-age=31536000, immutable",
    },
  });
}
