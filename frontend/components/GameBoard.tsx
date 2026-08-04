"use client";

/**
 * رندر تختهٔ دوز ۱۲مهره‌ای. مختصات نقاط و خطوط اتصال دقیقاً مطابق
 * توپولوژی ADJACENCY در backend/app/game_engine/constants.py است —
 * اگر آن فایل تغییر کند، این کامپوننت هم باید هماهنگ شود.
 */

type BoardProps = {
  occupancy: Record<string, string | null>; // "0".."23" -> "white" | "black" | null
  onPointClick: (point: number) => void;
  selectedPoint: number | null;
};

const CENTER = 300;

// ترتیب هر مربع: 0=بالا-چپ 1=بالا-وسط 2=بالا-راست 3=راست-وسط
//                4=پایین-راست 5=پایین-وسط 6=پایین-چپ 7=چپ-وسط
function squarePoints(halfSize: number): [number, number][] {
  const s = halfSize;
  return [
    [-s, -s],
    [0, -s],
    [s, -s],
    [s, 0],
    [s, s],
    [0, s],
    [-s, s],
    [-s, 0],
  ];
}

const RADII = [260, 170, 90]; // بیرونی، میانی، داخلی

const POSITIONS: [number, number][] = RADII.flatMap((r) =>
  squarePoints(r).map(([x, y]) => [CENTER + x, CENTER + y] as [number, number]),
);

// خطوط ضلعی هر مربع (۴ خط × ۳ مربع) + خطوط اتصالی میانی و مورب گوشه‌ها
const EDGES: [number, number][] = [
  // اضلاع مربع بیرونی
  [0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 6], [6, 7], [7, 0],
  // اضلاع مربع میانی
  [8, 9], [9, 10], [10, 11], [11, 12], [12, 13], [13, 14], [14, 15], [15, 8],
  // اضلاع مربع داخلی
  [16, 17], [17, 18], [18, 19], [19, 20], [20, 21], [21, 22], [22, 23], [23, 16],
  // اتصال میانی‌ها بین سه مربع
  [1, 9], [9, 17], [3, 11], [11, 19], [5, 13], [13, 21], [7, 15], [15, 23],
  // اتصال مورب گوشه‌ها (ویژگی نسخه‌ی ۱۲مهره‌ای)
  [0, 8], [8, 16], [2, 10], [10, 18], [4, 12], [12, 20], [6, 14], [14, 22],
];

export default function GameBoard({ occupancy, onPointClick, selectedPoint }: BoardProps) {
  return (
    <svg viewBox="0 0 600 600" style={{ width: "100%", maxWidth: 520 }}>
      {EDGES.map(([a, b], i) => (
        <line
          key={i}
          x1={POSITIONS[a][0]}
          y1={POSITIONS[a][1]}
          x2={POSITIONS[b][0]}
          y2={POSITIONS[b][1]}
          stroke="#8a6d3b"
          strokeWidth={2}
        />
      ))}

      {POSITIONS.map(([x, y], point) => {
        const owner = occupancy[String(point)];
        const isSelected = selectedPoint === point;
        return (
          <g key={point} onClick={() => onPointClick(point)} style={{ cursor: "pointer" }}>
            <circle cx={x} cy={y} r={16} fill="#f5e6c8" stroke="#8a6d3b" strokeWidth={2} />
            {owner && (
              <circle
                cx={x}
                cy={y}
                r={13}
                fill={owner === "white" ? "#f8f8f8" : "#222"}
                stroke={isSelected ? "#c0392b" : "#555"}
                strokeWidth={isSelected ? 3 : 1}
              />
            )}
            {!owner && isSelected && (
              <circle cx={x} cy={y} r={16} fill="none" stroke="#c0392b" strokeWidth={3} />
            )}
          </g>
        );
      })}
    </svg>
  );
}
