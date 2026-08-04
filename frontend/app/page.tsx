"use client";

import { useState } from "react";
import { nativeBridge } from "@/lib/nativeBridge";

export default function HomePage() {
  const [location, setLocation] = useState<string>("");

  async function handleGetLocation() {
    if (!nativeBridge.isAvailable()) {
      setLocation("این قابلیت فقط داخل اپ اندروید در دسترس است.");
      return;
    }
    const { lat, lng } = await nativeBridge.getLocation();
    setLocation(`${lat}, ${lng}`);
  }

  return (
    <main>
      <h1>Hybrid App — Next.js</h1>
      <button onClick={handleGetLocation}>دریافت موقعیت مکانی</button>
      {location && <p>{location}</p>}
    </main>
  );
}
