// Quick Robo hexapod: servo bench test for an ESP32-S3 and one PCA9685.
//
// Wiring
//   PCA9685 VCC -> ESP32 3V3 (never the V+ pin beside it), GND -> GND,
//   SDA -> GPIO 8, SCL -> GPIO 9.
//   The buck (6.0 V) -> the PCA9685's V+ screw terminal. One servo on channel 0.
//   Clock calibration only, bench supply off: a jumper from channel 15's PWM
//   pin (never its V+ pin) to GPIO 4.
//
// Arduino IDE: board "ESP32S3 Dev Module", library "Adafruit PWM Servo Driver
// Library". Serial Monitor at 115200 baud, line ending "New Line".
// Nothing moves until you type a command. Type h for the list.

#include <Arduino.h>
#include <Wire.h>
#include <Preferences.h>
#include <Adafruit_PWMServoDriver.h>

const uint8_t PCA_ADDR = 0x40;  // 0x41 for a board with A0 bridged
const int SDA_GPIO = 8, SCL_GPIO = 9;
const int CAL_GPIO = 4;         // calibration input, jumpered to channel 15
const int CAL_CH = 15;
const float US_MIN = 500, US_MAX = 2500;  // nothing outside this is ever sent
const float SWEEP_SPEED = 300;  // us per second
const uint16_t STAGGER = 200;   // ticks between the channels' pulse starts

Adafruit_PWMServoDriver pca(PCA_ADDR, Wire);
Preferences prefs;
char oscKey[8];
bool pcaOk = false, calibrated = false;

uint32_t oscHz = 25000000;  // the PCA9685's real clock; cal measures it
uint8_t prescale = 121;
float frameHz = 50;         // servo frames per second
float speedUs = 600;        // move speed in us per second (0 = jump)

struct Chan { bool on; float cur, target; };
Chan ch[16];

const float SWEEP[3] = {1000, 2000, 1500};
int sweepCh = -1, sweepStep = 0;
int heatCh = -1, heatMin = -1;
uint32_t heatStart = 0;

char line[64];
int lineLen = 0;
uint32_t lastChar = 0;
bool sawEol = false;

void help() {
  Serial.println(
    "\nCommands (ch = channel 0-15, us = pulse length in microseconds):\n"
    "  c 0         centre channel 0 (1500 us)\n"
    "  p 0 1200    move channel 0 to 1200 us (normal travel 1000-2000)\n"
    "  sweep 0     slow sweep 1000 -> 2000 -> 1500 us\n"
    "  off 0       stop channel 0's pulses (an analog servo goes limp)\n"
    "  x           stop everything\n"
    "  heat 0      bench test 1: hold for 15 min, a reading every minute\n"
    "  stall 0     bench test 2: a 1.5 s stall while you hold the arm (stall 0 3000: 3 s)\n"
    "  speed 600   move speed in us per second (0 = jump)\n"
    "  hz 50       frames per second, 40-100\n"
    "  cal         bench test 6: measure this board's clock (jumper ch 15's PWM pin to GPIO 4)\n"
    "  osc         show the clock (osc 25300000 sets it by hand)\n"
    "  scan        list I2C devices\n"
    "  st          status");
}

void scan() {
  int n = 0;
  Serial.print("I2C devices:");
  for (uint8_t a = 1; a < 127; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) {
      Serial.printf(" 0x%02X", a);
      if (a == 0x70) Serial.print(" (all-call, not a board)");
      n++;
    }
  }
  Serial.println(n ? "" : " none");
}

float frameRate() { return oscHz / (4096.0f * (prescale + 1)); }

void writeUs(int c, float us) {
  float tickUs = (prescale + 1) * 1e6f / oscHz;  // one PCA9685 step: about 4.9 us at 50 Hz
  uint16_t ticks = (uint16_t)lroundf(us / tickUs);
  uint16_t on = (c * STAGGER) % 4096;  // staggered starts, so the servos don't all draw at once
  pca.setPWM(c, on, (on + ticks) % 4096);
}

void relax(int c) {
  pca.setPWM(c, 0, 4096);  // full off: no pulses at all
  ch[c].on = false;
  if (c == sweepCh) sweepCh = -1;
  if (c == heatCh) heatCh = -1;
}

void relaxAll() {
  for (int c = 0; c < 16; c++) relax(c);
}

void applyFreq() {
  pca.setOscillatorFrequency(oscHz);
  pca.setPWMFreq(frameHz);
  prescale = pca.readPrescale();
  for (int c = 0; c < 16; c++)
    if (ch[c].on) writeUs(c, ch[c].cur);
}

void setOsc(uint32_t hz) {
  oscHz = hz;
  calibrated = true;
  prefs.putUInt(oscKey, oscHz);
  applyFreq();
}

void jumpTo(int c, float us) {
  ch[c].on = true;
  ch[c].cur = ch[c].target = us;
  writeUs(c, us);
}

void moveTo(int c, float us) {
  if (us < US_MIN || us > US_MAX) {
    Serial.printf("%.0f us is outside %.0f-%.0f: not sent\n", us, US_MIN, US_MAX);
    return;
  }
  Serial.printf("Channel %d -> %.0f us\n", c, us);
  if (us < 1000 || us > 2000) Serial.println("Past 1000-2000 us: type x if it buzzes against its end stop.");
  if (c == sweepCh) sweepCh = -1;
  // A limp servo can't be ramped (where it sits is unknown), so it jumps.
  if (!ch[c].on || speedUs <= 0) jumpTo(c, us);
  else ch[c].target = us;
}

void updateMoves(float dt) {
  for (int c = 0; c < 16; c++) {
    Chan &k = ch[c];
    if (!k.on || k.cur == k.target) continue;
    float step = (c == sweepCh ? SWEEP_SPEED : speedUs) * dt;
    if (step <= 0 || fabsf(k.target - k.cur) <= step) k.cur = k.target;
    else k.cur += (k.target > k.cur) ? step : -step;
    writeUs(c, k.cur);
  }
}

void startSweep(int c) {
  if (!ch[c].on) jumpTo(c, 1500);
  sweepCh = c;  // one channel sweeps at a time
  sweepStep = 0;
  ch[c].target = SWEEP[0];
  Serial.println("Sweeping 1000 -> 2000 -> 1500 us. It should turn smoothly, with no jumps or dead spots.");
}

void updateSweep() {
  if (sweepCh < 0 || ch[sweepCh].cur != ch[sweepCh].target) return;
  if (++sweepStep < 3) {
    ch[sweepCh].target = SWEEP[sweepStep];
    return;
  }
  sweepCh = -1;
  Serial.println("Sweep done.");
}

void startHeat(int c) {
  if (!ch[c].on) jumpTo(c, 1500);
  heatCh = c;
  heatStart = millis();
  heatMin = -1;
  Serial.printf("Heat test on channel %d: holding %.0f us for 15 min, 0.25 kg on a 10 cm arm, the arm level.\n",
                c, ch[c].target);
  Serial.println("Stop early (x) if the case passes 70 C or it smells hot.");
}

void updateHeat() {
  if (heatCh < 0) return;
  int m = (millis() - heatStart) / 60000;
  if (m != heatMin && m <= 15) {
    heatMin = m;
    Serial.printf("%2d min: write down the current (A) and the case temperature\n", m);
    if (m == 15)
      Serial.printf("Done. Bench test 3: hold the arm up, type off %d, and feel whether it goes limp. "
                    "It lets go by itself in 1 minute.\n", heatCh);
  }
  if (m >= 16) {
    int c = heatCh;
    relax(c);
    Serial.printf("Channel %d relaxed: heat test over.\n", c);
  }
}

void stallTest(int c, float ms) {
  if (ms <= 0) ms = 1500;
  if (ms < 300) ms = 300;
  if (ms > 3000) ms = 3000;
  jumpTo(c, 1500);
  Serial.println("Hold the far end of the arm firmly so it can't turn. Stall in 3 s.");
  for (int i = 3; i > 0; i--) {
    Serial.printf("%d...\n", i);
    delay(1000);
  }
  jumpTo(c, 1800);
  Serial.println("Stalling: read the meter now.");
  delay((uint32_t)ms);
  relax(c);
  Serial.println("Released. About 2.5 A is a real MG996R, 1.3-1.5 A a weak clone.");
}

// Averages 25 frames of channel 15's pulses on GPIO 4. False if nothing is there.
bool measure(float &frame, float &high) {
  const int N = 25;
  if (!pulseIn(CAL_GPIO, HIGH, 100000)) return false;
  double hi = 0, lo = 0;
  for (int i = 0; i < N; i++) {
    unsigned long h = pulseIn(CAL_GPIO, HIGH, 100000);
    unsigned long l = pulseIn(CAL_GPIO, LOW, 100000);
    if (!h || !l) return false;
    hi += h;
    lo += l;
  }
  high = hi / N;
  frame = 1e6 / ((hi + lo) / N);
  return true;
}

void calibrate() {
  pinMode(CAL_GPIO, INPUT_PULLDOWN);
  jumpTo(CAL_CH, 1500);
  delay(100);
  float frame = 0, high = 0;
  if (!measure(frame, high)) {
    relax(CAL_CH);
    Serial.println("cal: no pulses on GPIO 4. Jumper channel 15's PWM pin to GPIO 4, then cal again.");
    return;
  }
  uint32_t osc = (uint32_t)(frame * 4096.0 * (prescale + 1) + 0.5);
  Serial.printf("cal: frames at %.2f Hz and 1500 us came out %.1f us, so the clock is %.3f MHz\n",
                frame, high, osc / 1e6);
  if (osc < 20000000 || osc > 30000000) {
    relax(CAL_CH);
    Serial.println("cal: that's outside 20-30 MHz, so something is wrong. Not saved.");
    return;
  }
  setOsc(osc);
  delay(100);
  if (measure(frame, high))
    Serial.printf("cal: now %.2f Hz frames, and 1500 us comes out %.1f us. Saved for this board.\n", frame, high);
  relax(CAL_CH);
}

void status() {
  Serial.printf("PCA9685 at 0x%02X %s. Clock %.3f MHz (%s), prescale %d, frames %.2f Hz, speed %.0f us/s\n",
                PCA_ADDR, pcaOk ? "found" : "NOT FOUND", oscHz / 1e6,
                calibrated ? "calibrated" : "not calibrated", prescale, frameRate(), speedUs);
  for (int c = 0; c < 16; c++)
    if (ch[c].on) Serial.printf("  channel %d: %.0f us (going to %.0f)\n", c, ch[c].cur, ch[c].target);
}

int chanArg(const char *a) {
  if (!a || !isdigit((unsigned char)a[0])) return -1;
  int c = atoi(a);
  return c <= 15 ? c : -1;
}

void handle(char *s) {
  char *cmd = strtok(s, " \t");
  if (!cmd) return;
  char *a1 = strtok(NULL, " \t");
  char *a2 = strtok(NULL, " \t");
  for (char *p = cmd; *p; p++) *p = tolower((unsigned char)*p);

  if (!strcmp(cmd, "h") || !strcmp(cmd, "?") || !strcmp(cmd, "help")) { help(); return; }
  if (!strcmp(cmd, "scan")) { scan(); return; }
  if (!pcaOk) { Serial.println("No PCA9685: fix the wiring, then press the ESP32's reset button."); return; }
  if (!strcmp(cmd, "x")) { relaxAll(); Serial.println("All off."); return; }
  if (!strcmp(cmd, "st")) { status(); return; }
  if (!strcmp(cmd, "cal")) { calibrate(); return; }
  if (!strcmp(cmd, "speed")) {
    if (a1) speedUs = fmaxf(0, atof(a1));
    Serial.printf("Speed %.0f us/s\n", speedUs);
    return;
  }
  if (!strcmp(cmd, "hz")) {
    if (a1) {
      float f = atof(a1);
      if (f >= 40 && f <= 100) { frameHz = f; applyFreq(); }
      else Serial.println("hz: 40-100. MG996Rs are analog: faster frames make more heat.");
    }
    Serial.printf("Frames %.2f Hz\n", frameRate());
    return;
  }
  if (!strcmp(cmd, "osc")) {
    if (a1) {
      uint32_t o = strtoul(a1, NULL, 10);
      if (o >= 20000000 && o <= 30000000) setOsc(o);
      else Serial.println("osc: in Hz, 20000000-30000000");
    }
    Serial.printf("Clock %.3f MHz (%s)\n", oscHz / 1e6, calibrated ? "calibrated" : "not calibrated");
    return;
  }
  if (!strcmp(cmd, "off")) {
    if (!a1) { relaxAll(); Serial.println("All off."); return; }
    int c = chanArg(a1);
    if (c < 0) { Serial.println("off: channel 0-15"); return; }
    relax(c);
    Serial.printf("Channel %d off.\n", c);
    return;
  }

  bool chanCmd = !strcmp(cmd, "c") || !strcmp(cmd, "p") || !strcmp(cmd, "sweep") ||
                 !strcmp(cmd, "heat") || !strcmp(cmd, "stall");
  if (!chanCmd) { Serial.println("? Type h for the commands."); return; }
  int c = chanArg(a1);
  if (c < 0) { Serial.println("Give a channel 0-15, for example: c 0"); return; }
  if (!strcmp(cmd, "c")) moveTo(c, 1500);
  else if (!strcmp(cmd, "p")) {
    if (a2) moveTo(c, atof(a2));
    else Serial.println("p <ch> <us>, for example p 0 1200");
  }
  else if (!strcmp(cmd, "sweep")) startSweep(c);
  else if (!strcmp(cmd, "heat")) startHeat(c);
  else stallTest(c, a2 ? atof(a2) : 0);
}

void readSerial() {
  while (Serial.available()) {
    char k = Serial.read();
    lastChar = millis();
    if (k == '\r' || k == '\n') {
      sawEol = true;
      if (lineLen) { line[lineLen] = 0; lineLen = 0; handle(line); }
    } else if (lineLen < (int)sizeof(line) - 1) {
      line[lineLen++] = k;
    }
  }
  // Monitor set to "No line ending": run the line after a short pause.
  if (!sawEol && lineLen && millis() - lastChar > 500) { line[lineLen] = 0; lineLen = 0; handle(line); }
}

void setup() {
  // First, stop every output. The PCA9685 runs on the ESP32's 3V3, so a reset
  // or a re-flash doesn't reset it, and it would keep sending the old pulses.
  Wire.begin(SDA_GPIO, SCL_GPIO);
  Wire.beginTransmission(PCA_ADDR);
  Wire.write(PCA9685_ALLLED_OFF_H);
  Wire.write(0x10);  // the full-off bit
  Wire.endTransmission();

  Serial.begin(115200);
  for (uint32_t t = millis(); !Serial && millis() - t < 3000;) delay(10);
  delay(200);

  snprintf(oscKey, sizeof oscKey, "osc%02x", PCA_ADDR);
  prefs.begin("bench", false);
  uint32_t saved = prefs.getUInt(oscKey, 0);
  calibrated = saved != 0;
  if (calibrated) oscHz = saved;
  for (int c = 0; c < 16; c++) ch[c] = {false, 1500.0f, 1500.0f};

  pcaOk = pca.begin();
  Serial.println("\nQuick Robo servo bench test");
  if (!pcaOk) {
    Serial.printf("No PCA9685 at 0x%02X. Check VCC -> 3V3, GND -> GND, SDA -> GPIO 8, SCL -> GPIO 9, then press reset.\n",
                  PCA_ADDR);
    Serial.println("If the scan finds it at another address, change PCA_ADDR at the top of the sketch.");
    scan();
  } else {
    pca.setOutputMode(true);  // totem pole: servos need a driven signal
    applyFreq();
    relaxAll();
    Serial.printf("PCA9685 found at 0x%02X, all outputs off. Clock %.3f MHz (%s), frames %.2f Hz.\n",
                  PCA_ADDR, oscHz / 1e6, calibrated ? "calibrated" : "not calibrated yet: run cal", frameRate());
  }
  help();
}

void loop() {
  readSerial();
  static uint32_t last = millis();
  uint32_t now = millis();
  if (now - last < 20) return;
  float dt = (now - last) / 1000.0f;
  if (dt > 0.05f) dt = 0.05f;  // after a blocking test, don't leap
  last = now;
  if (!pcaOk) return;
  updateMoves(dt);
  updateSweep();
  updateHeat();
}
