import { channels, createLineReader, parseLine, throttlePercent } from "./protocol.mjs";

const button = document.querySelector("#connection-button");
const status = document.querySelector("#connection-status");
const message = document.querySelector("#connection-message");
const mode = document.querySelector("#mode");
const updatedAt = document.querySelector("#updated-at");
const template = document.querySelector("#channel-template");
const clock = new Intl.DateTimeFormat("zh-CN", { timeStyle: "medium", hourCycle: "h23" });
const cards = new Map();
const staleAfterMs = 1200;
let connection = null;

for (const channel of channels) {
  const card = template.content.firstElementChild.cloneNode(true);
  card.dataset.channel = channel.key;
  card.querySelector("h3").textContent = channel.name;
  card.querySelector(".channel-pin").textContent = channel.pin;
  document.querySelector(`#${channel.group}-cards`).append(card);
  cards.set(channel.key, {
    card,
    value: card.querySelector(".throttle-value"),
    width: card.querySelector('[data-metric="width"]'),
    duty: card.querySelector('[data-metric="duty"]'),
    frequency: card.querySelector('[data-metric="frequency"]'),
  });
}

function setStatus(state, label, detail) {
  if (status.dataset.state !== state) status.dataset.state = state;
  if (status.textContent !== label) status.textContent = label;
  if (message.textContent !== detail) message.textContent = detail;
}

function renderChannel(elements, sample, emptyState) {
  const percent = sample ? throttlePercent(sample.width) : 0;
  const direction = percent < 0 ? "reverse" : percent > 0 ? "forward" : "neutral";
  elements.card.dataset.signal = sample ? direction : emptyState;
  elements.card.style.setProperty("--fill-left", `${50 + Math.min(0, percent / 2)}%`);
  elements.card.style.setProperty("--fill-width", `${Math.abs(percent) / 2}%`);
  const labels = { waiting: "等待数据", absent: "无信号", stale: "数据停更" };
  elements.value.textContent = sample ? `${percent > 0 ? "+" : ""}${percent}%` : labels[emptyState];
  elements.width.textContent = sample ? `${sample.width} µs` : "—";
  elements.duty.textContent = sample?.duty == null ? "—" : `${sample.duty.toFixed(2)}%`;
  elements.frequency.textContent = sample?.frequency == null ? "—" : `${sample.frequency.toFixed(2)} Hz`;
}

function resetReadings() {
  mode.textContent = "—";
  updatedAt.textContent = "—";
  for (const card of cards.values()) renderChannel(card, null, "waiting");
}

function receiveLine(session, line) {
  const entry = parseLine(line);
  if (!entry || connection !== session || session.closing) return;

  if (entry.type === "firmware") {
    session.firmware = entry.value;
    if (session.firmware !== "SIMPLE-0.5") {
      setStatus("waiting", "等待兼容数据", `当前固件为 ${session.firmware}。本页读取 SIMPLE-0.5 的六路 PWM 数据。`);
    }
    return;
  }
  if (entry.type === "mode") {
    session.mode = entry.value;
    return;
  }

  session.frameAt = performance.now();
  updatedAt.textContent = clock.format(new Date());
  mode.textContent = session.mode ?? "—";
  setStatus("live", "正在接收", session.firmware === "SIMPLE-0.5" ? "SIMPLE-0.5 · 实时数据" : "已收到六路 PWM 数据。");
  for (const [key, card] of cards) renderChannel(card, entry.values.get(key), "absent");
}

async function readSerial(session) {
  const decoder = new TextDecoder();
  const receive = createLineReader((line) => receiveLine(session, line));
  let readError = false;

  try {
    while (!session.closing) {
      const { value, done } = await session.reader.read();
      if (done || session.closing) break;
      receive(decoder.decode(value, { stream: true }));
    }
  } catch {
    readError = !session.closing;
  } finally {
    session.reader.releaseLock();
    try { await session.port.close(); } catch { /* The device may already be unplugged. */ }
    connection = null;
    resetReadings();
    button.dataset.connected = "false";
    button.textContent = "连接 ESP32";
    button.disabled = false;
    if (session.closing) {
      setStatus("idle", "已断开", "重新连接后继续读取。" );
    } else {
      setStatus("error", "串口已中断", readError ? "检查 USB 连接后重新选择设备。" : "设备已离线，重新接入后再连接。");
    }
  }
}

async function connectSerial() {
  button.disabled = true;
  setStatus("waiting", "正在连接", "请在浏览器串口列表中选择 CP210x。");
  let port;
  let opened = false;
  try {
    port = await navigator.serial.requestPort();
    await port.open({ baudRate: 115200, dataBits: 8, stopBits: 1, parity: "none", flowControl: "none" });
    opened = true;
    const reader = port.readable.getReader();
    connection = { port, reader, closing: false, frameAt: null, mode: null, firmware: null };
    button.dataset.connected = "true";
    button.textContent = "断开连接";
    setStatus("waiting", "串口已连接", "正在等待 SIMPLE-0.5 数据…");
    void readSerial(connection);
  } catch (error) {
    if (opened) {
      try { await port.close(); } catch { /* Closing a removed port can fail. */ }
    }
    if (error.name === "NotFoundError") {
      setStatus("idle", "未连接", "选择串口后即可读取数据。");
    } else {
      setStatus("error", "连接失败", "检查 USB，并关闭 VS Code 或其他网页里的串口监视器后重试。");
    }
  } finally {
    button.disabled = false;
  }
}

button.addEventListener("click", async () => {
  if (connection) {
    button.disabled = true;
    connection.closing = true;
    setStatus("waiting", "正在断开", "正在释放串口。");
    try { await connection.reader.cancel(); } catch { /* The reader may already have stopped. */ }
  } else {
    await connectSerial();
  }
});

setInterval(() => {
  if (connection?.frameAt == null || connection.closing || status.dataset.state !== "live") return;
  if (performance.now() - connection.frameAt > staleAfterMs) {
    setStatus("stale", "数据停更", "串口仍打开，超过 1.2 秒未收到完整 PWM 数据。");
    mode.textContent = "—";
    connection.mode = null;
    for (const card of cards.values()) renderChannel(card, null, "stale");
  }
}, 250);

if (!window.isSecureContext || !("serial" in navigator)) {
  button.disabled = true;
  setStatus("error", "串口不可用", "请用桌面 Edge 或 Chrome 打开此页面的本地地址。");
}
