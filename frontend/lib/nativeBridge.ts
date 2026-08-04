/**
 * پل ارتباطی با Flutter. وقتی وب‌اپ داخل WebView اندروید اجرا شود،
 * Flutter یک JavaScriptChannel با نام `FlutterBridge` تزریق می‌کند.
 * اگر در مرورگر معمولی اجرا شود (بدون Flutter)، این توابع باید
 * gracefully fallback کنند (مثلاً درخواست GPS با Geolocation API خود مرورگر).
 */

type BridgeResponse<T> = { requestId: string; payload: T };

declare global {
  interface Window {
    FlutterBridge?: { postMessage: (message: string) => void };
    __bridgeCallbacks?: Record<string, (payload: unknown) => void>;
  }
}

function isNativeShell(): boolean {
  return typeof window !== "undefined" && Boolean(window.FlutterBridge);
}

function callNative<T>(action: string, payload: Record<string, unknown> = {}): Promise<T> {
  return new Promise((resolve, reject) => {
    if (!isNativeShell()) {
      reject(new Error(`FlutterBridge در دسترس نیست (اکشن: ${action})`));
      return;
    }

    const requestId = crypto.randomUUID();
    window.__bridgeCallbacks ??= {};
    window.__bridgeCallbacks[requestId] = (response) => resolve(response as T);

    window.FlutterBridge!.postMessage(JSON.stringify({ action, requestId, payload }));
  });
}

/** Flutter پس از دریافت پاسخ Native، این تابع سراسری را صدا می‌زند. */
export function receiveFromNative(response: BridgeResponse<unknown>): void {
  const callback = window.__bridgeCallbacks?.[response.requestId];
  if (callback) {
    callback(response.payload);
    delete window.__bridgeCallbacks![response.requestId];
  }
}

if (typeof window !== "undefined") {
  (window as unknown as Record<string, unknown>).receiveFromNative = receiveFromNative;
}

export const nativeBridge = {
  isAvailable: isNativeShell,
  getLocation: () => callNative<{ lat: number; lng: number }>("getLocation"),
  takePhoto: () => callNative<{ base64: string }>("takePhoto"),
  pickFile: () => callNative<{ path: string; name: string }>("pickFile"),
  registerFcmToken: (token: string) => callNative<void>("registerFcmToken", { token }),
};
