"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import {
  connectGameSocket,
  sendChat,
  sendJoinQueue,
  sendMove,
  sendPlace,
  sendRemove,
  type GameMessage,
} from "@/lib/gameSocket";
import GameBoard from "@/components/GameBoard";

type ChatEntry = { from: string; text: string };

export default function PlayPage() {
  const router = useRouter();
  const wsRef = useRef<WebSocket | null>(null);

  const [status, setStatus] = useState<"idle" | "waiting" | "matched" | "disconnected">("idle");
  const [myColor, setMyColor] = useState<string | null>(null);
  const [opponentName, setOpponentName] = useState<string | null>(null);
  const [board, setBoard] = useState<Record<string, string | null>>({});
  const [state, setState] = useState<string>("");
  const [currentColor, setCurrentColor] = useState<string>("");
  const [whiteReserve, setWhiteReserve] = useState<number>(0);
  const [blackReserve, setBlackReserve] = useState<number>(0);
  const [pendingSource, setPendingSource] = useState<number | null>(null);
  const [chat, setChat] = useState<ChatEntry[]>([]);
  const [chatInput, setChatInput] = useState("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    const token = window.localStorage.getItem("access_token");
    if (!token) {
      router.push("/login");
      return;
    }

    const ws = connectGameSocket(token, handleMessage);
    wsRef.current = ws;
    return () => ws.close();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function handleMessage(message: GameMessage) {
    switch (message.type) {
      case "waiting_for_opponent":
        setStatus("waiting");
        break;
      case "matched":
        setStatus("matched");
        setMyColor(message.your_color as string);
        setOpponentName(message.opponent_name as string);
        break;
      case "state":
        setBoard((message.board as Record<string, string | null>) ?? {});
        setState(message.state as string);
        setCurrentColor(message.current_color as string);
        setWhiteReserve((message.white_reserve as number) ?? 0);
        setBlackReserve((message.black_reserve as number) ?? 0);
        break;
      case "chat":
        setChat((prev) => [...prev, { from: message.from as string, text: message.text as string }]);
        break;
      case "opponent_disconnected":
        setStatus("disconnected");
        break;
      case "error":
        setErrorMsg(message.message as string);
        break;
      case "game_over":
        setErrorMsg(`بازی تمام شد: ${message.result}`);
        break;
    }
  }

  function handlePointClick(point: number) {
    const ws = wsRef.current;
    if (!ws) return;
    if (myColor !== currentColor) {
      setErrorMsg("الان نوبت شما نیست.");
      return;
    }
    setErrorMsg(null);

    if (state === "PLACE") {
      sendPlace(ws, point);
    } else if (state === "MOVE") {
      if (pendingSource === null) {
        setPendingSource(point);
      } else {
        sendMove(ws, pendingSource, point);
        setPendingSource(null);
      }
    } else if (state === "REMOVE") {
      sendRemove(ws, point);
    }
  }

  function handleSendChat() {
    const ws = wsRef.current;
    if (!ws || !chatInput.trim()) return;
    sendChat(ws, chatInput);
    setChatInput("");
  }

  return (
    <main>
      <h1>بازی دوز ۱۲ مهره‌ای</h1>

      {status === "idle" && (
        <button onClick={() => wsRef.current && sendJoinQueue(wsRef.current)}>
          پیدا کردن حریف
        </button>
      )}
      {status === "waiting" && <p>در حال جست‌وجوی حریف...</p>}
      {status === "matched" && (
        <p>
          رنگ شما: {myColor} — حریف: {opponentName}
        </p>
      )}
      {status === "disconnected" && <p>حریف قطع شد.</p>}
      {errorMsg && <p style={{ color: "red" }}>{errorMsg}</p>}

      <p>حالت فعلی: {state} — نوبت: {currentColor}</p>
      <p>استخر سفید: {whiteReserve} — استخر مشکی: {blackReserve}</p>
      {myColor === currentColor && <p style={{ fontWeight: "bold" }}>نوبت شماست</p>}

      <GameBoard occupancy={board} onPointClick={handlePointClick} selectedPoint={pendingSource} />

      <section>
        <h2>چت</h2>
        <div>
          {chat.map((entry, i) => (
            <p key={i}>
              <strong>{entry.from}:</strong> {entry.text}
            </p>
          ))}
        </div>
        <input value={chatInput} onChange={(e) => setChatInput(e.target.value)} />
        <button onClick={handleSendChat}>ارسال</button>
      </section>
    </main>
  );
}
