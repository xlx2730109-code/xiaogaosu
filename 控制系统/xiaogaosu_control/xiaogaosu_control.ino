/*
 * 小高速 ESP32-S3 底盘控制固件 FW=SIMPLE-0.5
 * 与 控制系统/esp32_control_simple/src/main.cpp 源码同步，供 Arduino IDE 编译与 Jetson 联调。
 *
 * Arduino IDE 配置（Arduino-ESP32 2.0.17）：
 * - 板型：ESP32S3 Dev Module
 * - Flash Mode：QIO
 * - Flash Size：16MB
 * - Partition Scheme：16MB 默认分区
 * - PSRAM：OPI PSRAM
 * - 使用板载 USB-UART（CP210x）时，USB CDC On Boot 选 Disabled
 *
 * 通道与运动说明：
 * - 遥控接收机已完成油门与转向差速混控，ESP32 不做二次混控。
 * - CH2（GPIO15）原样转发至左侧 GPIO4（左前）、GPIO5（左后）。
 * - CH4（GPIO16）原样转发至右侧 GPIO6（右前）、GPIO7（右后）。
 *
 * - GPIO4～7 各使用一个独立 RMT 发送通道。
 *
 * Jetson 串口格式与调试命令（115200 波特率）：
 * - 只读状态无需发送命令；上电后约每 300 ms 输出两行：
 *   MODE=PASS|FIX | CH2=<us|NO_PULSE> CH4=<us|NO_PULSE> | OUT_L=<us> OUT_R=<us>
 * - PWM 行显示 IN_CH2、IN_CH4 与 OUT_LF/LR/RF/RR 各路脉宽、占空比、频率。
 *   输出周期按各独立通道的提交间隔计算。超过 100 ms 未更新显示 NO_PULSE。
 * - 支持串口命令：HELP | FIX <1100-1900> | FIX L|R <1100-1900> | STOP
 *   （FIX 限时 5 秒，约 71 Hz，结束后自动发 1500 us 回中并恢复 PASS 模式）
 */

#include <Arduino.h>
#include <driver/rmt.h>
#include <driver/uart.h>
#include <esp_timer.h>
#include <ctype.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

namespace {

constexpr uint16_t kMinPulseUs = 800;
constexpr uint16_t kMaxPulseUs = 2200;
constexpr int64_t kPulseTimeoutUs = 100000;
constexpr uint32_t kReportIntervalMs = 300;
constexpr uint32_t kFixPeriodMs = 14;
constexpr uint32_t kFixTimeoutMs = 5000;
constexpr uint16_t kFixMinUs = 1100;
constexpr uint16_t kFixMaxUs = 1900;
constexpr uint16_t kNeutralUs = 1500;
constexpr size_t kSerialRxPerLoop = 32;
constexpr size_t kSerialTxPerLoop = 48;

enum SideIndex : uint8_t { Left, Right };
enum class Mode : uint8_t { Pass, Fix, Neutral };

struct Signal {
    uint16_t widthUs = 0;
    uint32_t periodUs = 0;
    int64_t atUs = 0;
};

struct ReceiverInput {
    explicit ReceiverInput(gpio_num_t gpio) : pin(gpio) {}

    gpio_num_t pin;
    int64_t riseAtUs = 0;
    uint32_t periodUs = 0;
    bool awaitingFall = false;
    Signal latest;
};

struct MotorOutput {
    MotorOutput(gpio_num_t gpio, rmt_channel_t txChannel, SideIndex sideIndex)
        : pin(gpio), channel(txChannel), side(sideIndex) {}

    gpio_num_t pin;
    rmt_channel_t channel;
    SideIndex side;
    int64_t lastInputAtUs = 0;
    Signal latest;
    rmt_item32_t pulse{};
};

ReceiverInput receivers[] = {ReceiverInput(GPIO_NUM_15), ReceiverInput(GPIO_NUM_16)};
MotorOutput motors[] = {
    {GPIO_NUM_4, RMT_CHANNEL_0, Left},
    {GPIO_NUM_5, RMT_CHANNEL_1, Left},
    {GPIO_NUM_6, RMT_CHANNEL_2, Right},
    {GPIO_NUM_7, RMT_CHANNEL_3, Right},
};
constexpr size_t kMotorCount = sizeof(motors) / sizeof(motors[0]);
constexpr uint8_t kAllMotors = (1U << kMotorCount) - 1U;

portMUX_TYPE inputLock = portMUX_INITIALIZER_UNLOCKED;
Mode mode = Mode::Pass;
uint8_t pendingMotorMask = 0;
uint16_t fixWidthUs[] = {kNeutralUs, kNeutralUs};
uint32_t fixStartedAtMs = 0;
uint32_t lastFixFrameMs = 0;
uint32_t lastReportMs = 0;
int64_t passAfterUs = 0;
bool stoppedByCommand = false;

char commandBuffer[64]{};
size_t commandLength = 0;
bool discardCommand = false;
char serialOutput[512]{};
size_t serialLength = 0;
size_t serialSent = 0;

#if ARDUINO_USB_CDC_ON_BOOT
HardwareSerial &controlSerial = Serial0;
#else
HardwareSerial &controlSerial = Serial;
#endif

void queueSerial(const char *format, ...) {
    const size_t available = sizeof(serialOutput) - serialLength;
    va_list args;
    va_start(args, format);
    const int length = vsnprintf(serialOutput + serialLength, available, format, args);
    va_end(args);
    if (length > 0 && static_cast<size_t>(length) < available) {
        serialLength += length;
    }
}

void drainSerial() {
    if (serialSent == serialLength) {
        return;
    }
    const size_t length = min(kSerialTxPerLoop, serialLength - serialSent);
    // Direct FIFO writes return immediately, including when the UART is busy.
    const int written = uart_tx_chars(UART_NUM_0, serialOutput + serialSent, length);
    if (written > 0) {
        serialSent += static_cast<size_t>(written);
        if (serialSent == serialLength) {
            serialSent = 0;
            serialLength = 0;
        }
    }
}

void IRAM_ATTR capturePulse(void *argument) {
    auto &input = *static_cast<ReceiverInput *>(argument);
    const int64_t nowUs = esp_timer_get_time();
    if (gpio_get_level(input.pin)) {
        const int64_t period = nowUs - input.riseAtUs;
        input.periodUs = input.riseAtUs > 0 && period < kPulseTimeoutUs
            ? static_cast<uint32_t>(period) : 0;
        input.riseAtUs = nowUs;
        input.awaitingFall = true;
        return;
    }
    if (!input.awaitingFall) {
        return;
    }

    input.awaitingFall = false;
    const int64_t width = nowUs - input.riseAtUs;
    if (width < kMinPulseUs || width > kMaxPulseUs) {
        return;
    }

    portENTER_CRITICAL_ISR(&inputLock);
    input.latest.widthUs = static_cast<uint16_t>(width);
    input.latest.periodUs = input.periodUs;
    input.latest.atUs = nowUs;
    portEXIT_CRITICAL_ISR(&inputLock);
}

bool fresh(const Signal &signal, int64_t nowUs) {
    return signal.atUs > 0 && nowUs - signal.atUs < kPulseTimeoutUs;
}

bool trySend(MotorOutput &motor, uint16_t widthUs) {
    if (rmt_wait_tx_done(motor.channel, 0) != ESP_OK) {
        return false;
    }
    motor.pulse.duration0 = widthUs;
    const int64_t nowUs = esp_timer_get_time();
    ESP_ERROR_CHECK(rmt_write_items(motor.channel, &motor.pulse, 1, false));
    motor.latest.periodUs = fresh(motor.latest, nowUs)
        ? static_cast<uint32_t>(nowUs - motor.latest.atUs) : 0;
    motor.latest.widthUs = widthUs;
    motor.latest.atUs = nowUs;
    return true;
}

void beginNeutral(bool requested) {
    if (mode != Mode::Neutral) {
        mode = Mode::Neutral;
        pendingMotorMask = kAllMotors;
        stoppedByCommand = requested;
    }
}

void beginFix(uint16_t leftUs, uint16_t rightUs, uint32_t nowMs) {
    fixWidthUs[Left] = leftUs;
    fixWidthUs[Right] = rightUs;
    fixStartedAtMs = nowMs;
    lastFixFrameMs = nowMs;
    pendingMotorMask = kAllMotors;
    mode = Mode::Fix;
}

void updateOutputs(const Signal *inputs, uint32_t nowMs, int64_t nowUs) {
    if (mode == Mode::Fix) {
        if (nowMs - fixStartedAtMs >= kFixTimeoutMs) {
            beginNeutral(false);
        } else if (nowMs - lastFixFrameMs >= kFixPeriodMs) {
            lastFixFrameMs = nowMs;
            pendingMotorMask = kAllMotors;
        }
    }

    for (size_t index = 0; index < kMotorCount; ++index) {
        MotorOutput &motor = motors[index];
        if (mode == Mode::Pass) {
            const Signal &input = inputs[motor.side];
            if (input.atUs > passAfterUs && input.atUs > motor.lastInputAtUs &&
                fresh(input, nowUs) && trySend(motor, input.widthUs)) {
                motor.lastInputAtUs = input.atUs;
            }
            continue;
        }

        const uint8_t motorBit = 1U << index;
        const uint16_t widthUs = mode == Mode::Fix ? fixWidthUs[motor.side] : kNeutralUs;
        if ((pendingMotorMask & motorBit) != 0 && trySend(motor, widthUs)) {
            pendingMotorMask &= ~motorBit;
        }
    }

    if (mode == Mode::Neutral && pendingMotorMask == 0) {
        passAfterUs = esp_timer_get_time();
        mode = Mode::Pass;
        queueSerial(stoppedByCommand ? "STOPPED: sent 1500 us and returned to PASS mode\n"
                                    : "FIX ended; returned to PASS mode\n");
    }
}

bool parseWidth(const char *argument, uint16_t &widthUs) {
    char *end = nullptr;
    const long value = strtol(argument, &end, 10);
    if (end == argument || *end != '\0' || value < kFixMinUs || value > kFixMaxUs) {
        return false;
    }
    widthUs = static_cast<uint16_t>(value);
    return true;
}

void handleCommand(const char *line, uint32_t nowMs) {
    char command[12]{};
    char first[12]{};
    char second[12]{};
    char extra[2]{};
    const int fields = sscanf(line, "%11s %11s %11s %1s", command, first, second, extra);
    if (fields < 1) {
        return;
    }
    for (char *letter = command; *letter; ++letter) {
        *letter = static_cast<char>(toupper(static_cast<unsigned char>(*letter)));
    }
    if (strcmp(command, "HELP") == 0) {
        queueSerial("CMD: HELP | FIX <1100-1900> | FIX L|R <1100-1900> | STOP\n");
        return;
    }
    if (strcmp(command, "STOP") == 0) {
        beginNeutral(true);
        return;
    }
    if (strcmp(command, "FIX") != 0) {
        queueSerial("Unknown cmd; type HELP\n");
        return;
    }
    if (mode == Mode::Neutral) {
        queueSerial("Wait for PASS before starting FIX\n");
        return;
    }

    uint16_t widthUs = 0;
    if (fields == 2 && parseWidth(first, widthUs)) {
        beginFix(widthUs, widthUs, nowMs);
        queueSerial("FIX BOTH=%u us for 5 s\n", static_cast<unsigned>(widthUs));
        return;
    }
    const int side = toupper(static_cast<unsigned char>(first[0]));
    if (fields == 3 && first[1] == '\0' && (side == 'L' || side == 'R') &&
        parseWidth(second, widthUs)) {
        beginFix(side == 'L' ? widthUs : kNeutralUs, side == 'R' ? widthUs : kNeutralUs, nowMs);
        queueSerial("FIX %c=%u us (other=1500 us) for 5 s\n", side, static_cast<unsigned>(widthUs));
        return;
    }
    queueSerial("Usage: FIX <1100-1900> | FIX L|R <1100-1900>\n");
}

void readSerial(uint32_t nowMs) {
    for (size_t count = 0; count < kSerialRxPerLoop && controlSerial.available() > 0; ++count) {
        const int byte = controlSerial.read();
        if (byte == '\r' || byte == '\n') {
            if (commandLength != 0 && !discardCommand) {
                commandBuffer[commandLength] = '\0';
                handleCommand(commandBuffer, nowMs);
            }
            commandLength = 0;
            discardCommand = false;
        } else if (!discardCommand) {
            if (commandLength == sizeof(commandBuffer) - 1 || byte < ' ' || byte > '~') {
                discardCommand = true;
                queueSerial("Invalid or overlong command\n");
            } else {
                commandBuffer[commandLength++] = static_cast<char>(byte);
            }
        }
    }
}

void formatPwm(char *buffer, size_t length, const Signal &signal, int64_t nowUs) {
    if (!fresh(signal, nowUs)) {
        snprintf(buffer, length, "NO_PULSE");
        return;
    }
    if (signal.periodUs <= signal.widthUs) {
        snprintf(buffer, length, "%uus/--/--", static_cast<unsigned>(signal.widthUs));
        return;
    }

    const unsigned period = signal.periodUs;
    const unsigned duty = (signal.widthUs * 10000U + period / 2) / period;
    const unsigned frequency = (100000000U + period / 2) / period;
    snprintf(buffer, length, "%uus/%u.%02u%%/%u.%02uHz",
             static_cast<unsigned>(signal.widthUs), duty / 100, duty % 100,
             frequency / 100, frequency % 100);
}

void reportStatus(const Signal *inputs, uint32_t nowMs, int64_t nowUs) {
    if (nowMs - lastReportMs < kReportIntervalMs) {
        return;
    }
    lastReportMs = nowMs;
    if (serialLength != 0) {
        return;
    }

    char inputWidths[2][12]{};
    char pwm[2 + kMotorCount][40]{};
    for (size_t index = 0; index < 2; ++index) {
        if (fresh(inputs[index], nowUs)) {
            snprintf(inputWidths[index], sizeof(inputWidths[index]), "%u",
                     static_cast<unsigned>(inputs[index].widthUs));
        } else {
            strcpy(inputWidths[index], "NO_PULSE");
        }
        formatPwm(pwm[index], sizeof(pwm[index]), inputs[index], nowUs);
    }
    for (size_t index = 0; index < kMotorCount; ++index) {
        formatPwm(pwm[index + 2], sizeof(pwm[index + 2]), motors[index].latest, nowUs);
    }

    // Keep the existing Jetson summary format. The next line carries per-GPIO metrics.
    queueSerial("MODE=%s | CH2=%s CH4=%s | OUT_L=%u OUT_R=%u\n"
                "PWM (width/duty/freq) IN_CH2=%s IN_CH4=%s OUT_LF_GPIO4=%s OUT_LR_GPIO5=%s "
                "OUT_RF_GPIO6=%s OUT_RR_GPIO7=%s\n",
                mode == Mode::Pass ? "PASS" : "FIX", inputWidths[Left], inputWidths[Right],
                static_cast<unsigned>(motors[0].latest.widthUs),
                static_cast<unsigned>(motors[2].latest.widthUs),
                pwm[0], pwm[1], pwm[2], pwm[3], pwm[4], pwm[5]);
}

}  // namespace

void setup() {
    controlSerial.setTxBufferSize(0);
    controlSerial.begin(115200);
    for (auto &motor : motors) {
        rmt_config_t config = RMT_DEFAULT_CONFIG_TX(motor.pin, motor.channel);
        config.clk_div = 80;  // 80 MHz APB, 1 us per tick.
        ESP_ERROR_CHECK(rmt_config(&config));
        ESP_ERROR_CHECK(rmt_driver_install(motor.channel, 0, 0));
        motor.pulse.level0 = 1;
        motor.pulse.level1 = 0;
        motor.pulse.duration1 = 1;
    }

    for (auto &input : receivers) {
        pinMode(input.pin, INPUT_PULLDOWN);
        attachInterruptArg(input.pin, capturePulse, &input, CHANGE);
    }
    queueSerial("FW=SIMPLE-0.5 4-PWM CH2->GPIO4/5 CH4->GPIO6/7 | cmd: HELP / FIX <us> / FIX L|R <us> / STOP\n");
}

void loop() {
    const uint32_t nowMs = millis();
    readSerial(nowMs);

    Signal inputs[2];
    portENTER_CRITICAL(&inputLock);
    inputs[Left] = receivers[Left].latest;
    inputs[Right] = receivers[Right].latest;
    portEXIT_CRITICAL(&inputLock);

    updateOutputs(inputs, nowMs, esp_timer_get_time());
    reportStatus(inputs, nowMs, esp_timer_get_time());
    drainSerial();
}
