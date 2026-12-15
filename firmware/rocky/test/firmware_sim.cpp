// The whole firmware (rocky.ino and everything it uses) on a PC, against two simulated PCA9685s, a simulated
// FS-R6B and the serial console. It checks what the servos would actually be sent: nothing at boot, bench
// pulses, one servo at a time, standing, walking, show-mode gestures, losing the receiver, trims.
// The sensors are simulated at the Sensors class (sensors.cpp's 1-Wire driver needs the hardware); no Wi-Fi.
// Run: ./run_tests.sh
#include <algorithm>
#include <deque>
#include <map>
#include <string>
#include <vector>
#include <cstring>

#include "../app.h"
#include <ESPmDNS.h>
#include <Preferences.h>
#include <WiFi.h>
#include <WiFiUdp.h>
#include <Wire.h>

void setup();
void loop();

static int fails = 0, checks = 0;
#define CHECK(cond, ...)                          \
  do {                                            \
    checks++;                                     \
    if (!(cond)) {                                \
      fails++;                                    \
      printf("FAIL %s:%d: ", __FILE__, __LINE__); \
      printf(__VA_ARGS__);                        \
      printf("\n");                               \
    }                                             \
  } while (0)

// ------------------------------------------------------------------ time, pins, the receiver
static uint64_t T = 0;   // us
static int level[64];
static void (*isrFn[64])(void *);
static void *isrArg[64];

static bool rcOn = false;
static int rcW[NRC] = {1500, 1500, 1444, 1500, 1000, 1375};   // CH1..CH6 (us)
static uint64_t rcNext = 0;
struct Ev {
  uint64_t t;
  int ch, lvl;
};
static std::vector<Ev> pending;

static void advance(uint64_t us) {
  uint64_t end = T + us;
  for (;;) {
    if (rcOn && pending.empty() && rcNext <= end) {   // the next receiver frame: six pulses
      for (int ch = 0; ch < NRC; ch++) {
        pending.push_back({rcNext + 300 * ch, ch, 1});
        pending.push_back({rcNext + 300 * ch + (uint64_t)rcW[ch], ch, 0});
      }
      std::sort(pending.begin(), pending.end(), [](const Ev &a, const Ev &b) { return a.t < b.t; });
      rcNext += 20000;
    }
    if (pending.empty() || pending.front().t > end) break;
    Ev e = pending.front();
    pending.erase(pending.begin());
    if (e.t > T) T = e.t;
    int pin = PIN_RC[e.ch];
    level[pin] = e.lvl;
    if (isrFn[pin]) isrFn[pin](isrArg[pin]);
  }
  T = end;
}

static void receiverOn(bool on) {
  rcOn = on;
  pending.clear();
  rcNext = T + 1000;
}

unsigned long millis() { return (unsigned long)(T / 1000); }
unsigned long micros() { return (unsigned long)T; }
void delay(uint32_t ms) { advance(ms * 1000ULL); }
void delayMicroseconds(uint32_t us) { advance(us); }
void pinMode(uint8_t p, uint8_t m) {
  if (m == INPUT_PULLUP) level[p] = 1;
  if (m == INPUT_PULLDOWN) level[p] = 0;
}
int digitalRead(uint8_t p) { return level[p]; }
void digitalWrite(uint8_t p, uint8_t v) { level[p] = v; }
void attachInterruptArg(uint8_t p, void (*f)(void *), void *a, int) {
  isrFn[p] = f;
  isrArg[p] = a;
}
unsigned long pulseIn(uint8_t, uint8_t, unsigned long) { return 0; }   // no calibration jumper
static uint32_t ledRgb = 0;
void rgbLedWrite(uint8_t, uint8_t r, uint8_t g, uint8_t b) { ledRgb = (uint32_t)r << 16 | g << 8 | b; }

// ------------------------------------------------------------------ sensors, simulated at the class
static int simCount = 3;
static float simTemp = 30, simV = 11.9f;
void Sensors::begin() {}
int Sensors::count() const { return simCount; }
float Sensors::temp(int i) const { return i < simCount ? simTemp : NAN; }
float Sensors::hottest() const { return simCount ? simTemp : NAN; }
void Sensors::romId(int, char *out) const { strcpy(out, "28FF000000000000"); }
void Sensors::rescan() {}
float Sensors::vbat() const { return simV; }
float Sensors::vbatRatio() const { return VBAT_RATIO; }
void Sensors::setVbatRatio(float) {}

// ------------------------------------------------------------------ serial
static std::deque<char> serialIn;
static std::string serialOut;
static bool echo = false;
size_t HWCDC::write(uint8_t c) {
  serialOut += (char)c;
  if (echo) putchar(c);
  return 1;
}
int HWCDC::available() { return (int)serialIn.size(); }
int HWCDC::read() {
  if (serialIn.empty()) return -1;
  char c = serialIn.front();
  serialIn.pop_front();
  return c;
}
HWCDC Serial;
size_t Print::printf(const char *f, ...) {
  char b[1024];
  va_list a;
  va_start(a, f);
  int n = vsnprintf(b, sizeof b, f, a);
  va_end(a);
  if (n > (int)sizeof b - 1) n = sizeof b - 1;
  return write((const uint8_t *)b, n);
}

// ------------------------------------------------------------------ two PCA9685s on I2C
struct Pca {
  uint8_t addr;
  bool present;
  uint8_t r[256];
  float osc;
};
static Pca pca[2];
static void pcaPowerOn(Pca &p) {
  memset(p.r, 0, sizeof p.r);
  p.r[0x00] = 0x11;   // asleep, all-call on
  p.r[0x01] = 0x04;
  for (int ch = 0; ch < 16; ch++) p.r[6 + 4 * ch + 3] = 0x10;   // full off
  p.r[0xFD] = 0x10;
  p.r[0xFE] = 30;
}
static Pca *pcaAt(int a) {
  for (auto &p : pca)
    if (p.addr == a && p.present) return &p;
  return nullptr;
}
static void pcaWrite(Pca &p, const std::vector<uint8_t> &d) {
  if (d.empty()) return;
  uint8_t reg = d[0];
  for (size_t k = 1; k < d.size(); k++) {
    uint8_t v = d[k];
    if (reg == 0xFE) {
      if (p.r[0] & 0x10) p.r[0xFE] = v;   // the prescale takes only while asleep
    } else if (reg == 0x00) {
      p.r[0] = v & 0x7F;                  // writing RESTART clears it
    } else if (reg >= 0xFA && reg <= 0xFD) {
      for (int ch = 0; ch < 16; ch++) p.r[6 + 4 * ch + (reg - 0xFA)] = v;
      p.r[reg] = v;
    } else {
      p.r[reg] = v;
    }
    if (p.r[0] & 0x20) reg++;
  }
}
static uint16_t txAddr = 0;
static std::vector<uint8_t> tx;
static int rdReg = 0;
static std::deque<uint8_t> rx;
static int i2cWrites = 0;
TwoWire Wire;
bool TwoWire::begin(int, int, uint32_t) { return true; }
void TwoWire::setTimeOut(uint16_t) {}
void TwoWire::beginTransmission(uint16_t a) {
  txAddr = a;
  tx.clear();
}
size_t TwoWire::write(uint8_t b) {
  tx.push_back(b);
  return 1;
}
size_t TwoWire::write(const uint8_t *b, size_t n) {
  tx.insert(tx.end(), b, b + n);
  return n;
}
uint8_t TwoWire::endTransmission(bool stop) {
  std::vector<Pca *> to;
  if (txAddr == 0x70) {
    for (auto &p : pca)
      if (p.present && (p.r[0] & 1)) to.push_back(&p);
  } else if (Pca *p = pcaAt(txAddr)) {
    to.push_back(p);
  }
  if (to.empty()) return 2;
  i2cWrites++;
  if (!stop && tx.size() == 1) {
    rdReg = tx[0];
    return 0;
  }
  for (Pca *p : to) pcaWrite(*p, tx);
  return 0;
}
uint8_t TwoWire::requestFrom(int a, int n) {
  rx.clear();
  Pca *p = pcaAt(a);
  if (!p) return 0;
  for (int k = 0; k < n; k++) rx.push_back(p->r[(rdReg + k) & 0xFF]);
  return n;
}
int TwoWire::read() {
  if (rx.empty()) return -1;
  int v = rx.front();
  rx.pop_front();
  return v;
}

// What a channel puts out, in us (0: nothing).
static float pulse(int b, int ch) {
  const Pca &p = pca[b];
  if (!p.present || (p.r[0] & 0x10)) return 0;   // asleep: no output
  const uint8_t *r = p.r + 6 + 4 * ch;
  if (r[3] & 0x10) return 0;
  int on = r[0] | (r[1] & 0x0F) << 8, off = r[2] | (r[3] & 0x0F) << 8;
  return ((off - on + 4096) % 4096) * (p.r[0xFE] + 1) * 1e6f / p.osc;
}
static float servoUs(int leg, int j) { return pulse(SERVO_BOARD[leg], SERVO_CH[leg][j]); }
static int servosOn() {
  int n = 0;
  for (int i = 0; i < NLEG; i++)
    for (int j = 0; j < NJOINT; j++) n += servoUs(i, j) > 0;
  return n;
}
static int channelsOn(int b) {
  int n = 0;
  for (int ch = 0; ch < 16; ch++) n += pulse(b, ch) > 0;
  return n;
}

// ------------------------------------------------------------------ flash, Wi-Fi
static std::map<std::string, std::vector<uint8_t>> nvs;
static std::string ns;
static std::string key(const char *k) { return ns + "/" + k; }
template <typename V>
static V getv(const char *k, V def) {
  auto it = nvs.find(key(k));
  if (it == nvs.end() || it->second.size() != sizeof(V)) return def;
  V v;
  memcpy(&v, it->second.data(), sizeof v);
  return v;
}
template <typename V>
static size_t putv(const char *k, V v) {
  nvs[key(k)] = std::vector<uint8_t>((uint8_t *)&v, (uint8_t *)&v + sizeof v);
  return sizeof v;
}
bool Preferences::begin(const char *n, bool) {
  ns = n;
  return true;
}
void Preferences::end() {}
uint32_t Preferences::getUInt(const char *k, uint32_t d) { return getv(k, d); }
size_t Preferences::putUInt(const char *k, uint32_t v) { return putv(k, v); }
uint8_t Preferences::getUChar(const char *k, uint8_t d) { return getv(k, d); }
size_t Preferences::putUChar(const char *k, uint8_t v) { return putv(k, v); }
float Preferences::getFloat(const char *k, float d) { return getv(k, d); }
size_t Preferences::putFloat(const char *k, float v) { return putv(k, v); }
size_t Preferences::getBytesLength(const char *k) {
  auto it = nvs.find(key(k));
  return it == nvs.end() ? 0 : it->second.size();
}
size_t Preferences::getBytes(const char *k, void *b, size_t n) {
  auto it = nvs.find(key(k));
  if (it == nvs.end()) return 0;
  n = std::min(n, it->second.size());
  memcpy(b, it->second.data(), n);
  return n;
}
size_t Preferences::putBytes(const char *k, const void *b, size_t n) {
  nvs[key(k)] = std::vector<uint8_t>((const uint8_t *)b, (const uint8_t *)b + n);
  return n;
}
WiFiClass WiFi;
bool WiFiClass::mode(int) { return true; }
bool WiFiClass::setAutoReconnect(bool) { return true; }
int WiFiClass::begin(const char *, const char *) { return 0; }
bool WiFiClass::softAP(const char *, const char *) { return true; }
bool WiFiClass::setSleep(bool) { return true; }
int WiFiClass::status() { return 0; }
IPAddress WiFiClass::localIP() { return IPAddress(); }
IPAddress WiFiClass::softAPIP() { return IPAddress(); }
uint8_t WiFiClass::softAPgetStationNum() { return 0; }
// the laptop's side of the UDP console: packets in, the replies collected
static std::vector<std::string> udpIn, udpOut;
static std::string udpCur;
static bool udpHas = false;
uint8_t WiFiUDP::begin(uint16_t) { return 1; }
int WiFiUDP::parsePacket() {
  udpHas = !udpIn.empty();
  return udpHas ? (int)udpIn.front().size() : 0;
}
IPAddress WiFiUDP::remoteIP() { return IPAddress(); }
uint16_t WiFiUDP::remotePort() { return udpHas ? 50000 : 0; }
int WiFiUDP::read(char *buf, size_t max) {
  if (!udpHas) return 0;
  std::string pk = udpIn.front();
  udpIn.erase(udpIn.begin());
  size_t n = std::min(pk.size(), max);
  memcpy(buf, pk.data(), n);
  return (int)n;
}
int WiFiUDP::beginPacket(IPAddress, uint16_t) { udpCur.clear(); return 1; }
size_t WiFiUDP::write(const uint8_t *b, size_t n) { udpCur.append((const char *)b, n); return n; }
int WiFiUDP::endPacket() { udpOut.push_back(udpCur); return 1; }
MDNSResponder MDNS;
bool MDNSResponder::begin(const char *) { return true; }

// ------------------------------------------------------------------ driving it
static int worstJump = 0;      // the most servos that came on between two loop() calls
static int outOfRange = 0;     // pulses outside 500-2500 us
static void run(float s) {
  uint64_t end = T + (uint64_t)(s * 1e6);
  while (T < end) {
    int before = servosOn();
    loop();
    advance(100);
    int after = servosOn();
    worstJump = std::max(worstJump, after - before);
    for (int i = 0; i < NLEG; i++)
      for (int j = 0; j < NJOINT; j++) {
        float us = servoUs(i, j);
        if (us != 0 && (us < US_MIN - 3 || us > US_MAX + 3)) outOfRange++;
      }
  }
}
static void cmd(const char *s) {
  serialOut.clear();
  for (const char *p = s; *p; p++) serialIn.push_back(*p);
  serialIn.push_back('\n');
  run(0.02f);
}
static bool said(const char *s) { return serialOut.find(s) != std::string::npos; }
static bool near(float a, float b, float tol) { return fabsf(a - b) <= tol; }

int main() {
  for (int b = 0; b < 2; b++) {
    pca[b].addr = PCA_ADDR[b];
    pca[b].present = true;
    pca[b].osc = 25000000;
    pcaPowerOn(pca[b]);
  }
  // a board still sending a pulse from before a reset (it runs on the ESP32's 3V3): boot must stop it
  pca[0].r[0] = 0x21;
  pca[0].r[0xFE] = 121;
  pca[0].r[6 + 4 * 1 + 1] = 0;
  pca[0].r[6 + 4 * 1 + 2] = 0x33;
  pca[0].r[6 + 4 * 1 + 3] = 0x01;
  CHECK(pulse(0, 1) > 1000, "the stale pulse is there before boot");
  level[PIN_SDA] = level[PIN_SCL] = 1;

  // ---------------------------------------------------------------- boot
  setup();
  CHECK(channelsOn(0) == 0 && channelsOn(1) == 0, "boot: every output off (%d, %d on)", channelsOn(0), channelsOn(1));
  CHECK(!(pca[0].r[0] & 0x10) && !(pca[1].r[0] & 0x10), "boot: both boards awake");
  CHECK(pca[0].r[0xFE] == 121 && pca[1].r[0xFE] == 121, "boot: prescale 121 for 50 Hz (%d)", pca[0].r[0xFE]);
  CHECK(pca[0].r[1] == 0x04, "boot: totem-pole outputs");
  CHECK(said("Nothing moves until you ask"), "boot banner");
  run(1);
  CHECK(channelsOn(0) == 0 && channelsOn(1) == 0, "still nothing on a second later");
  CHECK(motion.mode() == M_OFF, "off at boot");
  cmd("scan");
  CHECK(said("0x40 (front board)") && said("0x41 (rear board)"), "scan finds both: %s", serialOut.c_str());
  cmd("st");
  CHECK(said("off") && said("Battery 11.90") && said("hottest servo 30.0 C"), "status: %s", serialOut.c_str());

  // ---------------------------------------------------------------- bench: one servo's two points
  cmd("servo LF.f");
  CHECK(near(servoUs(LF, FEMUR), 1500, 5) && servosOn() == 1, "servo LF.f: 1500 us, alone (%.0f, %d on)",
        servoUs(LF, FEMUR), servosOn());
  CHECK(pulse(0, 1) > 0, "LF femur is the front board's channel 1");
  cmd("+");
  CHECK(near(servoUs(LF, FEMUR), 1510, 5), "+ : 1510 (%.0f)", servoUs(LF, FEMUR));
  cmd("--");
  CHECK(near(servoUs(LF, FEMUR), 1460, 5), "-- : 1460 (%.0f)", servoUs(LF, FEMUR));
  cmd("us 1040");
  cmd("cw");
  CHECK(said("Now the other way"), "cw asks for ccw: %s", serialOut.c_str());
  cmd("us 1960");
  cmd("ccw");
  CHECK(said("saved") && servos.cal[LF][FEMUR].cw == 1040 && servos.cal[LF][FEMUR].ccw == 1960,
        "two points saved: %s", serialOut.c_str());
  cmd("done");
  CHECK(servosOn() == 0, "done: off again");
  cmd("servo RM.t");
  CHECK(pulse(1, 10) > 0 && servosOn() == 1, "RM tibia is the rear board's channel 10");
  cmd("us 1400");
  cmd("ccw");
  cmd("us 1500");
  cmd("cw");
  CHECK(said("don't make sense"), "a bad pair is refused: %s", serialOut.c_str());
  cmd("x");
  CHECK(servosOn() == 0, "x: all off");

  // ---------------------------------------------------------------- fit: one at a time
  worstJump = 0;
  cmd("fit");
  run(0.3f);
  int early = servosOn();
  run(2.0f);
  CHECK(early >= 2 && early <= 6 && servosOn() == 18, "fit: one at a time (%d after 0.3 s, %d after 2.3 s)", early,
        servosOn());
  CHECK(worstJump <= 1, "fit: never two at once (%d)", worstJump);
  bool all1500 = true;
  for (int i = 0; i < NLEG; i++)
    for (int j = 0; j < NJOINT; j++) all1500 &= near(servoUs(i, j), 1500, 5);
  CHECK(all1500, "fit: every servo at 1500 us");
  cmd("fit off");
  CHECK(servosOn() == 0, "fit off");

  // ---------------------------------------------------------------- the receiver: arm, stand, walk
  receiverOn(true);
  run(0.5f);
  CHECK(rc.link() && rcArmed, "receiver linked and armed (CH5 at sit)");
  CHECK(motion.mode() == M_OFF, "linked: still sitting");
  cmd("rc");
  CHECK(said("CH3 height  1444 us") && said("a frame every 20.0 ms"), "rc report: %s", serialOut.c_str());
  rcW[RC_STAND] = 2000;
  worstJump = 0;
  run(1.0f);
  CHECK(motion.mode() == M_WAKE, "CH5 up: waking (%s)", MODE_NAME[motion.mode()]);
  run(7.0f);
  CHECK(motion.mode() == M_STAND, "standing (%s)", MODE_NAME[motion.mode()]);
  CHECK(worstJump <= 1, "waking: one servo at a time (%d)", worstJump);
  CHECK(near(motion.height(), 100, 1.5f), "throttle at 1444 us: height %.1f", motion.height());
  float worstStand = 0;
  for (int i = 0; i < NLEG; i++)
    for (int j = 1; j < NJOINT; j++) worstStand = std::max(worstStand, fabsf(servoUs(i, j) - 1500));
  CHECK(worstStand < 8, "standing pose = the fit pose: femur and tibia within 8 us of 1500 (%.1f)", worstStand);
  rcW[RC_Y] = 2000;   // right stick forward
  run(3.0f);
  CHECK(motion.walking() && motion.gaitState().active() == G_RIPPLE, "walking, ripple from the knob");
  float vx, vy, wz;
  motion.gaitState().current(vx, vy, wz);
  CHECK(vx > 50 && fabsf(vy) < 1 && fabsf(wz) < 1, "forward: %.0f %.0f %.0f", vx, vy, wz);
  rcW[RC_Y] = 1500;
  rcW[RC_TURN] = 1000;   // left stick left: turn left
  run(2.0f);
  motion.gaitState().current(vx, vy, wz);
  CHECK(wz > 5, "turning left: %.1f deg/s", wz);
  rcW[RC_TURN] = 1500;
  run(3.0f);
  CHECK(!motion.walking(), "sticks centred: stopped");
  CHECK(outOfRange == 0, "no pulse outside 500-2500 us (%d)", outOfRange);

  // ---------------------------------------------------------------- show mode and a gesture
  rcW[RC_KNOB] = 1100;
  run(0.3f);
  CHECK(rcShow, "knob low: show mode");
  rcW[RC_X] = 2000;   // right stick full right, held
  run(0.5f);
  CHECK(motion.emoteRunning() == E_NONE, "not yet (0.5 s)");
  run(0.6f);
  CHECK(motion.emoteRunning() == E_WAVE_R, "held 1.1 s: wave-r (%s)",
        EMOTE_NAME[motion.emoteRunning()]);
  rcW[RC_X] = 1500;
  run(7.0f);
  CHECK(motion.emoteRunning() == E_NONE && motion.mode() == M_STAND, "wave done, standing");
  rcW[RC_KNOB] = 1375;
  run(0.3f);

  // ---------------------------------------------------------------- the transmitter switched off
  rcW[RC_Y] = 2000;
  run(1.0f);
  receiverOn(false);
  run(0.4f);
  CHECK(!rc.link(), "link lost after 250 ms");
  run(1.5f);
  CHECK(motion.mode() == M_LOWER || motion.mode() == M_REST || motion.mode() == M_OFF,
        "lost 1.9 s: sitting down (%s)", MODE_NAME[motion.mode()]);
  run(6.0f);
  CHECK(motion.mode() == M_OFF && servosOn() == 0, "sat, every servo off (%s, %d on)", MODE_NAME[motion.mode()],
        servosOn());
  // back on with CH5 still at stand: it must not jump up
  rcW[RC_Y] = 1500;
  receiverOn(true);
  run(1.0f);
  CHECK(rc.link() && !rcArmed && motion.mode() == M_OFF, "back on, CH5 at stand: not armed, still sitting");
  rcW[RC_STAND] = 1000;
  run(0.3f);
  rcW[RC_STAND] = 2000;
  run(0.3f);
  CHECK(motion.mode() == M_WAKE, "CH5 down and up: standing again (%s)", MODE_NAME[motion.mode()]);
  run(7.0f);
  rcW[RC_STAND] = 1000;
  run(5.0f);
  CHECK(motion.mode() == M_OFF, "CH5 down: sat (%s)", MODE_NAME[motion.mode()]);
  // standing on the receiver, then the transmitter off for good: the laptop takes over with stand
  rcW[RC_STAND] = 2000;
  run(7.5f);
  receiverOn(false);
  run(8.0f);
  CHECK(motion.mode() == M_OFF && (motion.locks() & LOCK_RC), "transmitter off for good: sat, locked");
  cmd("stand");
  CHECK(said("Standing up."), "console stand without the transmitter: %s", serialOut.c_str());
  run(7.0f);
  CHECK(motion.mode() == M_STAND && !(motion.locks() & LOCK_RC), "the laptop took over (%s)",
        MODE_NAME[motion.mode()]);
  run(2.0f);
  CHECK(motion.mode() == M_STAND, "and nothing sits it down again while the transmitter stays off");
  cmd("sit");
  run(5.0f);
  rcW[RC_STAND] = 1000;
  receiverOn(true);
  run(0.5f);

  // ---------------------------------------------------------------- console driving
  cmd("stand");
  run(7.0f);
  CHECK(motion.mode() == M_STAND, "console stand");
  cmd("walk 0 1 0 2");
  run(1.0f);
  motion.gaitState().current(vx, vy, wz);
  CHECK(vy > 20, "console walk left: %.0f", vy);
  run(3.0f);
  CHECK(!motion.walking(), "the walk ends by itself");
  cmd("emote hello");
  run(1.0f);
  CHECK(motion.emoteRunning() == E_HELLO, "emote hello");
  run(7.0f);
  cmd("servo LF.f");
  CHECK(said("Sit first"), "bench commands refused while standing");
  cmd("sit");
  run(5.0f);
  CHECK(motion.mode() == M_OFF && servosOn() == 0, "console sit");

  // ---------------------------------------------------------------- trims
  cmd("trim");
  run(2.5f);
  CHECK(motion.mode() == M_MANUAL && servosOn() == 18, "trim: the standing pose, every servo on (%d)", servosOn());
  float f0 = servoUs(LF, FEMUR), t0 = servoUs(RR, TIBIA);
  cmd("trim LF.f");
  cmd("+");
  cmd("+");
  run(0.1f);
  float f1 = servoUs(LF, FEMUR);
  // LF femur measured 1040 / 1960: 460 us per 45 deg clockwise; + femur is clockwise from its horn: the pulse falls.
  // The boards step in 4.88 us ticks, so each reading is within a tick.
  CHECK(near(f1 - f0, -460.0f / 45, 4.9f), "LF femur trim +1 deg: %.1f us (expect -10.2)", f1 - f0);
  cmd("trim RR.t");
  cmd("-");
  run(0.1f);
  CHECK(near(servoUs(RR, TIBIA) - t0, 500.0f / 45 * 0.5f, 4.9f), "RR tibia trim -0.5: %+.1f us (expect +5.6)",
        servoUs(RR, TIBIA) - t0);
  cmd("cal show");
  CHECK(said("cal set LF.f 1040 1960 1.0") && said("cal set RR.t 1000 2000 -0.5"), "cal show: %s",
        serialOut.substr(0, 200).c_str());
  {   // the same over Wi-Fi: two commands in one packet, each answered, the long one whole
    udpOut.clear();
    udpIn.push_back("cal show\nmood happy\n");
    run(0.05f);
    std::string all;
    for (auto &pk : udpOut) all += pk;
    int lines = 0;
    for (size_t k = all.find("cal set"); k != std::string::npos; k = all.find("cal set", k + 1)) lines++;
    CHECK(lines == 18 && all.find("cal set RR.t 1000 2000 -0.5") != std::string::npos &&
              all.find("Mood happy") != std::string::npos && udpOut.size() >= 2,
          "UDP console: %d cal lines, %d packets (%d bytes)", lines, (int)udpOut.size(), (int)all.size());
    bool fits = true;
    for (auto &pk : udpOut) fits &= pk.size() <= 1400;
    CHECK(fits, "UDP packets stay within 1400 bytes");
    udpIn.push_back("mood neutral");
    run(0.05f);
  }
  cmd("x");
  CHECK(servosOn() == 0 && motion.mode() == M_OFF, "x");

  // ---------------------------------------------------------------- manual leg moves
  cmd("leg LF 10 40 -110");
  run(3.0f);
  CHECK(servosOn() == 3 && near(motion.q[LF][COXA], 10, 0.1f) && near(motion.q[LF][FEMUR], 40, 0.1f),
        "leg LF: only its 3 servos, at the pose (%d on; %.1f %.1f %.1f)", servosOn(), motion.q[LF][0],
        motion.q[LF][1], motion.q[LF][2]);
  cmd("angle LF.t -200");
  run(3.0f);
  CHECK(near(motion.q[LF][TIBIA], TIBIA_MIN, 0.1f), "an angle past the limit stops at it (%.1f)", motion.q[LF][TIBIA]);
  cmd("x");

  // ---------------------------------------------------------------- a board that stops answering
  cmd("stand");
  run(7.0f);
  pca[1].present = false;
  run(0.5f);
  CHECK(motion.locks() & LOCK_FAULT, "rear board gone: fault");
  CHECK(motion.mode() == M_OFF && channelsOn(0) == 0, "fault: every servo off (%s, front %d on)",
        MODE_NAME[motion.mode()], channelsOn(0));
  cmd("stand");
  CHECK(said("Won't stand"), "refuses to stand: %s", serialOut.c_str());
  pca[1].present = true;
  pcaPowerOn(pca[1]);   // it lost power: back asleep, as at power-on
  run(1.5f);
  CHECK(!(motion.locks() & LOCK_FAULT) && !(pca[1].r[0] & 0x10) && pca[1].r[0xFE] == 121,
        "rear board back: set up again, fault cleared");
  CHECK(servosOn() == 0, "and still nothing on until asked");

  // ---------------------------------------------------------------- hot servos, a low battery, USB only
  cmd("stand");
  run(7.0f);
  simTemp = 51;
  run(0.1f);
  CHECK(motion.mode() == M_LOWER, "51 C: sitting down (%s)", MODE_NAME[motion.mode()]);
  run(5.0f);
  cmd("stand");
  CHECK(said("Won't stand: servos too hot"), "hot: refuses (%s)", serialOut.c_str());
  simTemp = 47;
  run(0.1f);
  cmd("stand");
  CHECK(said("Won't stand"), "47 C: still too hot (resumes below 45)");
  simTemp = 44;
  run(0.1f);
  cmd("stand");
  CHECK(said("Standing up"), "44 C: stands (%s)", serialOut.c_str());
  run(7.0f);
  simV = 10.2f;
  run(0.1f);
  CHECK(motion.mode() == M_LOWER, "10.2 V: sitting down (%s)", MODE_NAME[motion.mode()]);
  run(5.0f);
  simV = 10.8f;   // the pack recovers a little at rest: not enough
  run(0.1f);
  cmd("stand");
  CHECK(said("Won't stand"), "10.8 V after a low-battery sit: refuses (%s)", serialOut.c_str());
  simV = 11.6f;   // swapped for a charged pack
  run(0.1f);
  cmd("stand");
  CHECK(said("Standing up"), "charged pack: stands (%s)", serialOut.c_str());
  run(7.0f);
  cmd("sit");
  run(5.0f);
  simV = 0.4f;    // USB only: bench work goes on
  run(0.1f);
  CHECK(!(motion.locks() & LOCK_BATT), "USB only: no battery lock");
  simV = 11.9f;
  cmd("vbat");
  CHECK(said("11.90 V"), "vbat: %s", serialOut.c_str());

  // ---------------------------------------------------------------- no temperature sensors: the time budget
  simCount = 0;
  cmd("stand");
  rcW[RC_Y] = 1600;   // walking slowly, so the idle sit doesn't come first
  float up = 0;
  for (; up < 80 && !(motion.locks() & LOCK_BUDGET); up += 0.1f) run(0.1f);
  CHECK(near(up, BUDGET_S, 0.5f), "no sensors: the budget sits it down after %.1f s", up);
  rcW[RC_Y] = 1500;
  simCount = 3;
  run(6.0f);

  // ---------------------------------------------------------------- calibration survives a reboot
  servos.cal[LF][FEMUR] = calDefault();
  servos.begin();
  CHECK(servos.cal[LF][FEMUR].cw == 1040 && near(servos.cal[LF][FEMUR].trim, 1.0f, 0.01f), "calibration from flash");

  printf("firmware sim: %d checks, %d failed\n", checks, fails);
  return fails ? 1 : 0;
}
