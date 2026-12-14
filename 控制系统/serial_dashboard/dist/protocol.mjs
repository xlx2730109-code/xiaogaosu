export const channels = [
  { key: "IN_CH2", group: "input", name: "左侧输入", pin: "CH2 · GPIO15" },
  { key: "IN_CH4", group: "input", name: "右侧输入", pin: "CH4 · GPIO16" },
  { key: "OUT_LF_GPIO4", group: "output", name: "左前", pin: "GPIO4" },
  { key: "OUT_RF_GPIO6", group: "output", name: "右前", pin: "GPIO6" },
  { key: "OUT_LR_GPIO5", group: "output", name: "左后", pin: "GPIO5" },
  { key: "OUT_RR_GPIO7", group: "output", name: "右后", pin: "GPIO7" },
];

const pwmPrefix = "PWM (width/duty/freq) ";
const knownKeys = new Set(channels.map(({ key }) => key));
const samplePattern = /^(\d+)us\/(?:(\d+(?:\.\d+)?)%\/(\d+(?:\.\d+)?)Hz|--\/--)$/;

export function throttlePercent(width) {
  const percent = Math.round(((width - 1500) / 250) * 100);
  return Math.max(-100, Math.min(100, percent)) || 0;
}

export function parseLine(line) {
  const firmware = /^FW=([A-Z0-9][A-Z0-9.-]*)(?:\s|$)/i.exec(line);
  if (firmware) return { type: "firmware", value: firmware[1] };

  const mode = /^MODE=(PASS|FIX)\s*\|/.exec(line);
  if (mode) return { type: "mode", value: mode[1] };
  if (!line.startsWith(pwmPrefix)) return null;

  const values = new Map();
  for (const token of line.slice(pwmPrefix.length).trim().split(/\s+/)) {
    const separator = token.indexOf("=");
    if (separator < 0) return null;
    const key = token.slice(0, separator);
    if (!knownKeys.has(key) || values.has(key)) return null;
    const raw = token.slice(separator + 1);
    if (raw === "NO_PULSE") {
      values.set(key, null);
      continue;
    }

    const match = samplePattern.exec(raw);
    if (!match) return null;
    const width = Number(match[1]);
    const duty = match[2] === undefined ? null : Number(match[2]);
    const frequency = match[3] === undefined ? null : Number(match[3]);
    if (!Number.isSafeInteger(width) || width <= 0 ||
        (duty !== null && (!Number.isFinite(duty) || duty < 0 || duty > 100)) ||
        (frequency !== null && (!Number.isFinite(frequency) || frequency <= 0))) return null;
    values.set(key, { width, duty, frequency });
  }

  return values.size === channels.length ? { type: "pwm", values } : null;
}

export function createLineReader(onLine) {
  let line = "";
  let discarding = false;
  return (chunk) => {
    for (const char of chunk) {
      if (char === "\r" || char === "\n") {
        if (!discarding && line) onLine(line);
        line = "";
        discarding = false;
      } else if (!discarding) {
        if (line.length >= 512) {
          line = "";
          discarding = true;
        } else {
          line += char;
        }
      }
    }
  };
}
