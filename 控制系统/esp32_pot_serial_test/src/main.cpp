#include <Arduino.h>

namespace {

constexpr uint8_t kPotPin = 8;
constexpr int kVoltagePresentMv = 100;
constexpr int kMovementThresholdMv = 25;
constexpr uint32_t kMovementHoldMs = 1000;
constexpr uint32_t kReportIntervalMs = 200;
constexpr int kSamples = 8;

int referenceMv = 0;
int minMv = 0;
int maxMv = 0;
bool movementSeen = false;
uint32_t lastMovementMs = 0;

int readPotMv() {
    uint32_t sumMv = 0;
    for (int sample = 0; sample < kSamples; ++sample) {
        sumMv += analogReadMilliVolts(kPotPin);
    }
    return static_cast<int>(sumMv / kSamples);
}

}  // namespace

void setup() {
    Serial.begin(115200);
    pinMode(kPotPin, INPUT);
    analogSetPinAttenuation(kPotPin, ADC_6db);

    referenceMv = readPotMv();
    minMv = referenceMv;
    maxMv = referenceMv;
    Serial.println("FW=POT-SERIAL-TEST-0.1 ADC=GPIO8");
}

void loop() {
    const uint32_t nowMs = millis();
    const int potMv = readPotMv();
    minMv = min(minMv, potMv);
    maxMv = max(maxMv, potMv);

    if (abs(potMv - referenceMv) >= kMovementThresholdMv) {
        referenceMv = potMv;
        lastMovementMs = nowMs;
        movementSeen = true;
    }

    const bool moving = movementSeen && nowMs - lastMovementMs < kMovementHoldMs;
    const char *voltage = potMv >= kVoltagePresentMv ? "DETECTED" : "LOW_OR_ABSENT";
    Serial.printf("GPIO8=%d mV SIGNAL=%s MOVING=%s MIN=%d mV MAX=%d mV\n",
                  potMv, voltage, moving ? "YES" : "NO", minMv, maxMv);
    delay(kReportIntervalMs);
}
