/**
 * Bố cục gốc (Root Layout) của ứng dụng Next.js Griductive.
 * Nạp bộ phông chữ tự đóng gói (offline) qua `@fontsource`, cấu hình metadata trang và khung HTML/body mặc định.
 */
import type { Metadata } from "next";
import type { ReactNode } from "react";
import "@fontsource/atkinson-hyperlegible/400.css";
import "@fontsource/atkinson-hyperlegible/700.css";
import "@fontsource/newsreader/500.css";
import "@fontsource/newsreader/600.css";
import "@fontsource/newsreader/700.css";
import "@fontsource/source-code-pro/500.css";
import "@fontsource/source-code-pro/600.css";
import "@fontsource/source-code-pro/700.css";
import "./globals.css";

// Thông tin metadata SEO và biểu tượng favicon của ứng dụng.
export const metadata: Metadata = {
  title: "Griductive | Grid-Deduction Logic Puzzle",
  description:
    "Every person is criminal or innocent, and every clue is true. Deduce every verdict without guessing.",
  icons: {
    icon: "/assets/icon.svg",
  },
};

/**
 * Component bố cục gốc bao bọc toàn bộ các trang của ứng dụng.
 *
 * @param props Thuộc tính truyền vào component.
 * @param props.children Nội dung trang con sẽ được hiển thị bên trong `<body>`.
 * @returns Cấu trúc thẻ `<html>` và `<body>` gốc của ứng dụng.
 */
export default function RootLayout({
  children,
}: Readonly<{
  children: ReactNode;
}>) {
  return (
    <html lang="en" className="dark antialiased" suppressHydrationWarning>
      <body className="min-h-dvh bg-background text-ink selection:bg-coral/30">
        {children}
      </body>
    </html>
  );
}
