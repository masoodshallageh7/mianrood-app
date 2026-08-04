/**
 * پوششی نازک روی اتصال WebSocket بازی. فقط اتصال، ارسال پیام و
 * ثبت handler برای پیام‌های دریافتی را مدیریت می‌کند — منطق بازی
 * (قوانین، رندر صفحه) داخل این فایل نیست.
 */

const WS_BASE_URL =
  process.env.NEXT_PUBLIC_WS_BASE_URL ?? "ws://127.0.0.1:8000";

export type GameMessage = { type: string; [key: string]: unknown };

export function connectGameSocket(
  accessToken: string,
  onMessage: (message: GameMessage) => void,
): WebSocket {
  const ws = new WebSocket(`${WS_BASE_URL}/ws/game?token=${encodeURIComponent(accessToken)}`);

  ws.onmessage = (event) => {
    try {
      onMessage(JSON.parse(event.data));
    } catch {
      // پیام غیرقابل‌پارس؛ نادیده گرفته می‌شود
    }
  };

  return ws;
}

export function sendJoinQueue(ws: WebSocket): void {
  ws.send(JSON.stringify({ type: "join_queue" }));
}

export function sendPlace(ws: WebSocket, point: number): void {
  ws.send(JSON.stringify({ type: "move", action: "place", point }));
}

export function sendMove(ws: WebSocket, source: number, destination: number): void {
  ws.send(JSON.stringify({ type: "move", action: "move", source, destination }));
}

export function sendRemove(ws: WebSocket, point?: number): void {
  ws.send(JSON.stringify({ type: "move", action: "remove", point }));
}

export function sendChat(ws: WebSocket, text: string): void {
  ws.send(JSON.stringify({ type: "chat", text }));
}
