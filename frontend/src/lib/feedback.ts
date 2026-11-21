/**
 * Tiện ích tạo phản hồi âm thanh (Web Audio API) và rung xúc giác (Vibration API)
 * cho các tương tác trong trò chơi như lật thẻ, từ chối phán quyết, đánh dấu, gợi ý và chiến thắng.
 */

// Ngữ cảnh Web Audio dùng chung cho toàn bộ các hiệu ứng âm thanh.
let audioCtx: AudioContext | null = null;

/**
 * Khởi tạo hoặc lấy `AudioContext` hiện có và đánh thức nếu đang ở trạng thái tạm dừng.
 *
 * @returns Thể hiện `AudioContext` khả dụng, hoặc `null` nếu môi trường không hỗ trợ.
 */
function getCtx(): AudioContext | null {
  if (typeof window === "undefined") return null;
  const Ctx =
    window.AudioContext ||
    (window as unknown as { webkitAudioContext?: typeof AudioContext })
      .webkitAudioContext;
  if (!Ctx) return null;
  if (!audioCtx) audioCtx = new Ctx();
  if (audioCtx.state === "suspended") {
    void audioCtx.resume();
  }
  return audioCtx;
}

/**
 * Phát một nốt âm ngắn bằng bộ dao động Web Audio với đường bao âm lượng giảm dần.
 *
 * @param freq Tần số âm thanh tính bằng Hz.
 * @param durationSec Thời lượng phát nốt tính bằng giây.
 * @param type Dạng sóng bộ dao động (`sine`, `triangle`, `sawtooth`, `square`).
 * @param gainPeak Biên độ âm lượng cực đại (0..1).
 * @param delaySec Độ trễ trước khi bắt đầu phát tính bằng giây.
 */
function tone(
  freq: number,
  durationSec: number,
  type: OscillatorType = "sine",
  gainPeak = 0.06,
  delaySec = 0
): void {
  try {
    const ctx = getCtx();
    if (!ctx) return;
    const now = ctx.currentTime + delaySec;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = type;
    osc.frequency.setValueAtTime(freq, now);
    gain.gain.setValueAtTime(0.0001, now);
    gain.gain.exponentialRampToValueAtTime(gainPeak, now + 0.012);
    gain.gain.exponentialRampToValueAtTime(0.0001, now + durationSec);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(now);
    osc.stop(now + durationSec + 0.02);
  } catch {
    // ignore audio errors
  }
}

/**
 * Phát hiệu ứng âm thanh và rung xúc giác tương ứng với sự kiện trong trò chơi.
 *
 * @param kind Loại sự kiện cần phản hồi (`flip`, `reject`, `mark`, `hint`, `win`).
 * @param enabled Bật hoặc tắt phản hồi theo tùy chọn của người chơi.
 */
export function playFeedback(
  kind: "flip" | "reject" | "mark" | "hint" | "win",
  enabled: boolean
): void {
  if (!enabled) return;
  if (typeof navigator !== "undefined" && "vibrate" in navigator) {
    try {
      if (kind === "reject") navigator.vibrate([25, 35, 25]);
      else if (kind === "flip") navigator.vibrate(12);
      else if (kind === "win") navigator.vibrate([20, 40, 35]);
    } catch {
      // ignore vibration unsupported
    }
  }

  switch (kind) {
    case "flip":
      tone(520, 0.09, "triangle", 0.06);
      tone(680, 0.11, "triangle", 0.05, 0.045);
      break;
    case "reject":
      tone(210, 0.14, "sawtooth", 0.035);
      tone(165, 0.16, "sawtooth", 0.03, 0.07);
      break;
    case "mark":
      tone(440, 0.05, "sine", 0.035);
      break;
    case "hint":
      tone(587, 0.1, "sine", 0.045);
      break;
    case "win":
      tone(523.25, 0.14, "triangle", 0.06, 0);
      tone(659.25, 0.14, "triangle", 0.06, 0.09);
      tone(783.99, 0.22, "triangle", 0.065, 0.18);
      break;
  }
}
