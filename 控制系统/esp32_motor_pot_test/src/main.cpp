#include <Arduino.h>
#include <driver/rmt.h>
#include <stdlib.h>
#include <string.h>

namespace {

constexpr gpio_num_t kPotPin = GPIO_NUM_8;
constexpr gpio_num_t kEscPin = GPIO_NUM_9;
constexpr rmt_channel_t kOutputChannel = RMT_CHANNEL_0;
constexpr uint32_t kFrameMs = 14;
constexpr uint32_t kLowHoldMs = 1000;
constexpr uint32_t kNeutralBeforeRunMs = 3000;
constexpr uint32_t kRunTimeoutMs = 10000;
constexpr uint32_t kNeutralAfterStopMs = 1000;
constexpr int kMaxAdcMv = 1400;
constexpr int kMinSpanMv = 300;
constexpr int kRangeMarginMv = 60;
constexpr int kMaxThrottleDeltaUs = 100;
constexpr int kMaxRisePerFrameUs = 2;

enum class Mode { Locked, Arming, Running, Stopping };

Mode mode = Mode::Locked;
bool outputReady = false;
bool potLow = false;
bool hasAppliedThrottle = false;
uint32_t potLowSinceMs = 0;
uint32_t modeSinceMs = 0;
uint32_t lastFrameMs = 0;
uint32_t lastReportMs = 0;
int potMv = 0;
int potMinMv = 0;
int potMaxMv = 0;
int neutralUs = 0;
int limitUs = 0;
int outputUs = 0;
char line[48]{};
size_t lineLength = 0;
bool discardLine = false;

const char *modeName() {
    switch (mode) {
        case Mode::Locked: return "LOCKED";
        case Mode::Arming: return "ARMING";
        case Mode::Running: return "RUNNING";
        case Mode::Stopping: return "STOPPING";
    }
    return "UNKNOWN";
}

bool potInRange() {
    return potMaxMv > potMinMv && potMv >= potMinMv - kRangeMarginMv &&
           potMv <= min(kMaxAdcMv, potMaxMv + kRangeMarginMv);
}

int idleThresholdMv() {
    return potMinMv + max(20, (potMaxMv - potMinMv) / 25);
}

void stopRun(const char *reason, uint32_t nowMs) {
    if (mode == Mode::Arming || mode == Mode::Running) {
        mode = Mode::Stopping;
        modeSinceMs = nowMs;
        outputUs = neutralUs;
        Serial.printf("STOPPING: %s\n", reason);
    }
}

bool readPair(const char *args, int &first, int &second) {
    char *end = nullptr;
    const long a = strtol(args, &end, 10);
    if (end == args || *end != ' ' || a < 0 || a > 2000) {
        return false;
    }
    args = end;
    const long b = strtol(args, &end, 10);
    if (end == args || *end != '\0' || b < 0 || b > 2000) {
        return false;
    }
    first = static_cast<int>(a);
    second = static_cast<int>(b);
    return true;
}

void handleCommand(const char *command, uint32_t nowMs) {
    if (strcmp(command, "HELP") == 0) {
        Serial.println("CAL <low_mv> <high_mv> | ARM <stop_us> <limit_us> | STOP");
        return;
    }
    if (strcmp(command, "STOP") == 0) {
        stopRun("serial command", nowMs);
        return;
    }
    if (mode != Mode::Locked) {
        Serial.println("Wait for LOCKED or send STOP");
        return;
    }

    int first = 0;
    int second = 0;
    if (strncmp(command, "CAL ", 4) == 0 && readPair(command + 4, first, second) &&
        second <= kMaxAdcMv && second - first >= kMinSpanMv) {
        potMinMv = first;
        potMaxMv = second;
        potLow = false;
        Serial.printf("CAL OK: %d..%d mV\n", potMinMv, potMaxMv);
        return;
    }
    if (strncmp(command, "ARM ", 4) == 0 && readPair(command + 4, first, second) &&
        first >= 1000 && first <= 1600 && second > first && second <= first + kMaxThrottleDeltaUs) {
        if (!outputReady || !potLow || nowMs - potLowSinceMs < kLowHoldMs) {
            Serial.println("ARM rejected: check RMT, use CAL, and hold the knob at minimum for 1 s");
            return;
        }
        neutralUs = first;
        limitUs = second;
        outputUs = neutralUs;
        hasAppliedThrottle = false;
        mode = Mode::Arming;
        modeSinceMs = nowMs;
        Serial.printf("ARMING: stop=%d us limit=%d us, keep the knob at minimum\n", neutralUs, limitUs);
        return;
    }
    Serial.println("Invalid command or values. Type HELP");
}

void readSerial(uint32_t nowMs) {
    for (int count = 0; count < 48 && Serial.available() > 0; ++count) {
        const char byte = static_cast<char>(Serial.read());
        if (byte == '\r' || byte == '\n') {
            if (lineLength != 0 && !discardLine) {
                line[lineLength] = '\0';
                handleCommand(line, nowMs);
            }
            lineLength = 0;
            discardLine = false;
        } else if (lineLength == sizeof(line) - 1 || byte < ' ' || byte > '~') {
            discardLine = true;
        } else if (!discardLine) {
            line[lineLength++] = byte;
        }
    }
}

void updateMotor(uint32_t nowMs) {
    if (mode == Mode::Arming) {
        if (!potLow) {
            stopRun("knob moved during arming", nowMs);
        } else if (nowMs - modeSinceMs >= kNeutralBeforeRunMs) {
            mode = Mode::Running;
            modeSinceMs = nowMs;
        }
    } else if (mode == Mode::Running) {
        if (!potInRange() || nowMs - modeSinceMs >= kRunTimeoutMs || (hasAppliedThrottle && potLow)) {
            stopRun("potentiometer low/out of range, or test timeout", nowMs);
        } else if (!potLow) {
            const int targetUs = static_cast<int>(map(constrain(potMv, idleThresholdMv(), potMaxMv),
                                                      idleThresholdMv(), potMaxMv, neutralUs, limitUs));
            outputUs = min(targetUs, outputUs + kMaxRisePerFrameUs);
            hasAppliedThrottle = outputUs > neutralUs || hasAppliedThrottle;
        }
    } else if (mode == Mode::Stopping && nowMs - modeSinceMs >= kNeutralAfterStopMs) {
        mode = Mode::Locked;
        outputUs = 0;
    }

    if (mode != Mode::Locked) {
        rmt_item32_t pulse{};
        pulse.level0 = 1;
        pulse.duration0 = outputUs;
        pulse.duration1 = 1;
        if (rmt_write_items(kOutputChannel, &pulse, 1, true) != ESP_OK) {
            mode = Mode::Locked;
            outputUs = 0;
            outputReady = false;
            Serial.println("ESC output error; reset required");
        }
    }
}

}  // namespace

void setup() {
    Serial.begin(115200);
    pinMode(kPotPin, INPUT);
    pinMode(kEscPin, OUTPUT);
    digitalWrite(kEscPin, LOW);
    analogSetPinAttenuation(kPotPin, ADC_6db);

    rmt_config_t config = RMT_DEFAULT_CONFIG_TX(kEscPin, kOutputChannel);
    config.clk_div = 80;  // 80 MHz APB → 1 µs per tick.
    outputReady = rmt_config(&config) == ESP_OK && rmt_driver_install(kOutputChannel, 0, 0) == ESP_OK;
    Serial.printf("FW=MOTOR-POT-TEST-0.1 ADC=GPIO8 ESC=GPIO9 RMT=%s\n", outputReady ? "OK" : "ERROR");
    Serial.println("LOCKED; no ESC pulses. Type HELP");
}

void loop() {
    const uint32_t nowMs = millis();
    const bool frameDue = nowMs - lastFrameMs >= kFrameMs;
    if (frameDue) {
        lastFrameMs = nowMs;
        uint32_t sumMv = 0;
        for (int sample = 0; sample < 8; ++sample) {
            sumMv += analogReadMilliVolts(kPotPin);
        }
        potMv = static_cast<int>(sumMv / 8);
        const bool atMinimum = potInRange() && potMv <= idleThresholdMv();
        if (atMinimum && !potLow) {
            potLowSinceMs = nowMs;
        }
        potLow = atMinimum;
    }

    readSerial(nowMs);
    if (frameDue) {
        updateMotor(nowMs);
    }
    if (nowMs - lastReportMs >= 300) {
        lastReportMs = nowMs;
        Serial.printf("MODE=%s POT=%d mV OUT=%d us\n", modeName(), potMv, outputUs);
    }
    delay(1);
}
