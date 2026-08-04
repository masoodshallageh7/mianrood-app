const withPWA = require("next-pwa")({
  dest: "public",
  register: true,
  skipWaiting: true,
  // این دو گزینه باعث می‌شود Service Worker همیشه آخرین نسخه را از
  // شبکه بگیرد و کاربر با یک رفرش ساده به نسخه‌ی جدید UI برسد —
  // پیش‌نیاز اصلی هدف «آپدیت بدون انتشار نسخه‌ی جدید موبایل».
  runtimeCaching: [
    {
      urlPattern: /^https:\/\/.*\/api\/.*/,
      handler: "NetworkFirst",
      options: { cacheName: "api-cache" },
    },
    {
      urlPattern: /.*/,
      handler: "StaleWhileRevalidate",
      options: { cacheName: "app-shell" },
    },
  ],
});

/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
};

module.exports = withPWA(nextConfig);
