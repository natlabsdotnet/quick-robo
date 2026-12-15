#include "servos.h"

#include <Preferences.h>
#include <Wire.h>

#include "config.h"

// PCA9685 registers and bits
static const uint8_t MODE1 = 0x00, MODE2 = 0x01, LED0 = 0x06, ALL_OFF_H = 0xFD, PRESCALE = 0xFE;
static const uint8_t M1_RESTART = 0x80, M1_AI = 0x20, M1_SLEEP = 0x10, M1_ALLCALL = 0x01;
static const uint8_t M2_OUTDRV = 0x04;   // totem pole: servos need a driven signal
static const uint8_t FULL = 0x10;        // the full-on / full-off bit in an ON_H / OFF_H register
static const uint8_t ALL_CALL = 0x70;    // every board answers here (until told not to)
static const int CAL_CH = 15;
static const uint8_t CAL_VERSION = 1;

// A board that was mid-reply when the ESP32 reset can hold SDA low: clock it free.
static void busClear() {
  pinMode(PIN_SDA, INPUT_PULLUP);
  pinMode(PIN_SCL, INPUT_PULLUP);
  delayMicroseconds(10);
  if (digitalRead(PIN_SDA)) return;
  pinMode(PIN_SCL, OUTPUT_OPEN_DRAIN);
  for (int i = 0; i < 9 && !digitalRead(PIN_SDA); i++) {
    digitalWrite(PIN_SCL, LOW);
    delayMicroseconds(5);
    digitalWrite(PIN_SCL, HIGH);
    delayMicroseconds(5);
  }
  pinMode(PIN_SDA, OUTPUT_OPEN_DRAIN);   // a stop: SDA rises while SCL is high
  digitalWrite(PIN_SDA, LOW);
  delayMicroseconds(5);
  digitalWrite(PIN_SDA, HIGH);
  delayMicroseconds(5);
  pinMode(PIN_SDA, INPUT_PULLUP);
  pinMode(PIN_SCL, INPUT_PULLUP);
}

static bool writeTo(uint8_t addr, uint8_t reg, uint8_t v) {
  Wire.beginTransmission(addr);
  Wire.write(reg);
  Wire.write(v);
  return Wire.endTransmission() == 0;
}

static void oscKey(char *key, int b) { snprintf(key, 8, "osc%02x", PCA_ADDR[b]); }   // the bench sketch's keys

bool Servos::writeReg(int b, uint8_t reg, uint8_t v) { return writeTo(PCA_ADDR[b], reg, v); }

int Servos::readReg(int b, uint8_t reg) {
  Wire.beginTransmission(PCA_ADDR[b]);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return -1;
  if (Wire.requestFrom((int)PCA_ADDR[b], 1) != 1) return -1;
  return Wire.read();
}

uint8_t Servos::prescale(int b) const {
  int p = (int)(osc_[b] / (4096.0f * hz_) + 0.5f) - 1;   // as the Adafruit library (and the bench sketch)
  return (uint8_t)(p < 3 ? 3 : p > 255 ? 255 : p);
}

void Servos::allOff() {
  for (int b = 0; b < 2; b++) writeTo(PCA_ADDR[b], ALL_OFF_H, FULL);
  writeTo(ALL_CALL, ALL_OFF_H, FULL);
}

bool Servos::begin() {
  busClear();
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  Wire.setTimeOut(20);
  // First, stop every output. The boards run on the ESP32's 3V3, so a reset or a reflash doesn't reset
  // them, and they would keep sending the old pulses.
  allOff();

  Preferences p;
  p.begin("bench", false);
  for (int b = 0; b < 2; b++) {
    char key[8];
    oscKey(key, b);
    uint32_t o = p.getUInt(key, 0);
    oscSaved_[b] = o >= 20000000 && o <= 30000000;
    if (oscSaved_[b]) osc_[b] = o;
  }
  p.end();
  p.begin("rocky", false);
  hz_ = p.getUChar("hz", 50);
  if (hz_ < 40 || hz_ > 100) hz_ = 50;
  bool have = p.getUChar("calv", 0) == CAL_VERSION && p.getBytesLength("cal") == sizeof cal;
  if (have) p.getBytes("cal", cal, sizeof cal);
  p.end();
  for (int i = 0; i < NLEG; i++)
    for (int j = 0; j < NJOINT; j++) {
      if (!have) cal[i][j] = calDefault();
      if (!calSane(cal[i][j])) {   // never trust a half-measured pair
        ServoCal d = calDefault();
        cal[i][j].cw = d.cw;
        cal[i][j].ccw = d.ccw;
        cal[i][j].flags &= ~CAL_BENCH;
      }
      if (!(fabsf(cal[i][j].trim) <= 10)) cal[i][j].trim = 0;
    }
  clearRaw();
  for (int i = 0; i < NLEG; i++)
    for (int j = 0; j < NJOINT; j++) sent_[i][j] = 0;
  for (int b = 0; b < 2; b++) {
    for (int ch = 0; ch < 16; ch++) encode(b, ch, 0);
    if (setup(b)) sendFrame(b);
  }
  return healthy();
}

// Asleep to set the prescale (the outputs stop meanwhile), awake again, totem-pole outputs.
bool Servos::setup(int b) {
  ps_[b] = prescale(b);
  bool good = writeReg(b, MODE1, M1_SLEEP | M1_AI | M1_ALLCALL) && writeReg(b, PRESCALE, ps_[b]) &&
              writeReg(b, MODE1, M1_AI | M1_ALLCALL);
  delayMicroseconds(600);   // the oscillator needs 500 us
  good = good && writeReg(b, MODE1, M1_RESTART | M1_AI | M1_ALLCALL) && writeReg(b, MODE2, M2_OUTDRV);
  ok_[b] = good && readReg(b, PRESCALE) == ps_[b];
  fails_[b] = 0;
  return ok_[b];
}

void Servos::encode(int b, int ch, float us) {
  uint8_t *r = frame_[b] + 4 * ch;
  if (us <= 0) {   // full off: no pulses at all, an analog servo goes limp
    r[0] = r[1] = r[2] = 0;
    r[3] = FULL;
    return;
  }
  us = clampf(us, US_MIN, US_MAX);
  float tickUs = (ps_[b] + 1) * 1e6f / osc_[b];   // one step: about 4.9 us at 50 Hz
  uint16_t ticks = (uint16_t)lroundf(us / tickUs);
  // staggered starts, so the analog servos' drive pulses don't all begin together
  uint16_t on = (ch * STAGGER_TICKS + b * 100) % 4096, off = (on + ticks) % 4096;
  r[0] = on & 0xFF;
  r[1] = on >> 8;
  r[2] = off & 0xFF;
  r[3] = off >> 8;
}

bool Servos::sendFrame(int b) {
  Wire.beginTransmission(PCA_ADDR[b]);
  Wire.write(LED0);
  Wire.write(frame_[b], sizeof frame_[b]);   // 16 channels in one write (auto-increment)
  bool good = Wire.endTransmission() == 0;
  if (good) fails_[b] = 0;
  else if (++fails_[b] >= 3) ok_[b] = false;
  return good;
}

void Servos::write(const Angles q[NLEG], const uint8_t on[NLEG]) {
  for (int b = 0; b < 2; b++)
    for (int ch = 0; ch < 16; ch++) encode(b, ch, 0);
  for (int i = 0; i < NLEG; i++)
    for (int j = 0; j < NJOINT; j++) {
      float us = 0;
      if (raw_[i][j] > 0) us = raw_[i][j];
      else if (on[i] & (1 << j)) us = clampf(calPulse(cal[i][j], j, q[i][j]), US_MIN, US_MAX);
      sent_[i][j] = us;
      encode(SERVO_BOARD[i], SERVO_CH[i][j], us);
    }
  for (int b = 0; b < 2; b++) {
    if (calPin_[b] > 0) encode(b, CAL_CH, calPin_[b]);
    if (ok_[b]) sendFrame(b);
  }
}

void Servos::check() {
  for (int b = 0; b < 2; b++) {
    int m = readReg(b, MODE1);
    if (m < 0) {
      if (++fails_[b] >= 3) ok_[b] = false;
      continue;
    }
    // asleep: it lost power and reset. Not ok: it stopped answering a while. Either way, set it up again;
    // the next frame restores its pulses.
    if (!ok_[b] || (m & M1_SLEEP)) {
      if (setup(b)) sendFrame(b);
    }
  }
}

float Servos::frameHz() const { return osc_[0] / (4096.0f * (ps_[0] + 1)); }

bool Servos::setHz(int hz) {
  if (hz < 40 || hz > 100) return false;
  hz_ = hz;
  Preferences p;
  p.begin("rocky", false);
  p.putUChar("hz", hz_);
  p.end();
  for (int b = 0; b < 2; b++)
    if (setup(b)) sendFrame(b);
  return true;
}

bool Servos::setOsc(int b, uint32_t hz) {
  if (hz < 20000000 || hz > 30000000) return false;
  osc_[b] = hz;
  oscSaved_[b] = true;
  Preferences p;
  p.begin("bench", false);
  char key[8];
  oscKey(key, b);
  p.putUInt(key, hz);
  p.end();
  if (setup(b)) sendFrame(b);
  return true;
}

// Averages 25 frames of channel 15's pulses on PIN_CAL. False if nothing is there.
static bool measure(float &frame, float &high) {
  const int N = 25;
  if (!pulseIn(PIN_CAL, HIGH, 100000)) return false;
  double hi = 0, lo = 0;
  for (int i = 0; i < N; i++) {
    unsigned long h = pulseIn(PIN_CAL, HIGH, 100000);
    unsigned long l = pulseIn(PIN_CAL, LOW, 100000);
    if (!h || !l) return false;
    hi += h;
    lo += l;
  }
  high = hi / N;
  frame = 1e6 / ((hi + lo) / N);
  return true;
}

bool Servos::calibrateClock(int b, Print &out) {
  if (!ok_[b]) {
    out.printf("cal: board %d (0x%02X) isn't answering\n", b, PCA_ADDR[b]);
    return false;
  }
  pinMode(PIN_CAL, INPUT_PULLDOWN);
  calPin_[b] = 1500;
  encode(b, CAL_CH, 1500);
  sendFrame(b);
  delay(100);
  float frame = 0, high = 0;
  bool good = measure(frame, high);
  if (!good) {
    out.printf("cal: no pulses on GPIO %d. Jumper board %d's channel 15 PWM pin (never its V+) to GPIO %d.\n",
               PIN_CAL, b, PIN_CAL);
  } else {
    uint32_t o = (uint32_t)(frame * 4096.0 * (ps_[b] + 1) + 0.5);
    out.printf("cal: frames at %.2f Hz and 1500 us came out %.1f us, so the clock is %.3f MHz\n", frame, high, o / 1e6);
    if (o < 20000000 || o > 30000000) {
      out.println("cal: that's outside 20-30 MHz, so something is wrong. Not saved.");
      good = false;
    } else {
      setOsc(b, o);
      encode(b, CAL_CH, 1500);   // the frame was rebuilt for the new clock
      sendFrame(b);
      delay(100);
      if (measure(frame, high))
        out.printf("cal: now %.2f Hz frames, and 1500 us comes out %.1f us. Saved for board %d.\n", frame, high, b);
    }
  }
  calPin_[b] = 0;
  encode(b, CAL_CH, 0);
  sendFrame(b);
  return good;
}

void Servos::saveCal() {
  Preferences p;
  p.begin("rocky", false);
  p.putBytes("cal", cal, sizeof cal);
  p.putUChar("calv", CAL_VERSION);
  p.end();
}

void Servos::resetCal() {
  for (int i = 0; i < NLEG; i++)
    for (int j = 0; j < NJOINT; j++) cal[i][j] = calDefault();
  saveCal();
}

void Servos::raw(int leg, int j, float us) { raw_[leg][j] = us > 0 ? clampf(us, US_MIN, US_MAX) : 0; }

void Servos::clearRaw() {
  for (int i = 0; i < NLEG; i++)
    for (int j = 0; j < NJOINT; j++) raw_[i][j] = 0;
}

bool Servos::anyRaw() const {
  for (int i = 0; i < NLEG; i++)
    for (int j = 0; j < NJOINT; j++)
      if (raw_[i][j] > 0) return true;
  return false;
}

void Servos::scan(Print &out) {
  int n = 0;
  out.print("I2C devices:");
  for (uint8_t a = 1; a < 127; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) {
      out.printf(" 0x%02X", a);
      if (a == PCA_ADDR[0]) out.print(" (front board)");
      else if (a == PCA_ADDR[1]) out.print(" (rear board)");
      else if (a == ALL_CALL) out.print(" (all-call, not a board)");
      n++;
    }
  }
  out.println(n ? "" : " none");
}
