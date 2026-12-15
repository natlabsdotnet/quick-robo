// Rocky, the Quick Robo hexapod: the robot's firmware.
// ESP32-S3, two PCA9685s (front 0x40, rear 0x41), 18 MG996Rs, a FlySky FS-R6B receiver, DS18B20s on the
// servos, the battery on a divider, and the laptop (Rocky's voice) over Wi-Fi.
//
// Arduino IDE: board "ESP32S3 Dev Module" (esp32 core 4.0.0, checked); no libraries needed. Keep "Erase All Flash
// Before Sketch Upload" disabled: the calibration lives in flash. Serial Monitor at 115200 baud, "New Line".
// Nothing moves until you ask. Type h for the commands.
// Wiring and bring-up: docs/electronics.md. Calibration and first steps: docs/calibration.md.
//
// The walking logic (kin, calib, gait, motion) is plain C++ with host tests: test/run_tests.sh.

#include "app.h"

Motion motion;
Servos servos;
Rc rc;
Sensors sensors;
Net net;
ConsoleIn con;
bool rcArmed = false;
bool rcShow = false;

static uint32_t lastFrame = 0, lastCheck = 0;

// ------------------------------------------------------------------ the receiver
static int standPos = 0;     // CH5: -1 sit, +1 stand, 0 not known yet
static bool rcDrove = false; // the link was up while the robot was up: losing it sits the robot down
static uint32_t lostAt = 0;
static int zone = -1;        // CH6 knob: 0 show mode, 1 ripple, 2 tripod, 3 fast tripod
static const int ZONE_GAIT[4] = {-1, G_RIPPLE, G_TRIPOD, G_TRIPOD_FAST};
static bool gestureReady = false;
static int gesture = 0;
static uint32_t gestureT0 = 0;

// Show mode: a stick pushed to its end and held 0.8 s plays an emote; then it must come back first.
static void gestures(float rx, float ry, float lx, uint32_t ms) {
  const float end = 0.95f;
  int g = rx <= -end ? E_WAVE_L : rx >= end ? E_WAVE_R : ry >= end ? E_HELLO : ry <= -end ? E_BOUNCE
        : fabsf(lx) >= end ? E_LOOK : E_NONE;
  if (!gestureReady) {
    gestureReady = fabsf(rx) < 0.3f && fabsf(ry) < 0.3f && fabsf(lx) < 0.3f;
    gesture = E_NONE;
    return;
  }
  if (g != gesture) {
    gesture = g;
    gestureT0 = ms;
  } else if (g != E_NONE && ms - gestureT0 >= 800) {
    motion.emote(g);
    gestureReady = false;
    gesture = E_NONE;
  }
}

// Fills in the receiver's share of the inputs; height < 0 when it has none.
static void receiver(uint32_t ms, Inputs &in) {
  rc.update();
  Mode m = motion.mode();
  bool up = m == M_WAKE || m == M_RISE || m == M_STAND || m == M_LOWER || m == M_REST;
  if (!rc.link()) {
    rcArmed = false;
    standPos = 0;
    if (!up) rcDrove = false;
    if (rcDrove) {   // stop at once (the sticks read zero), sit after a moment
      if (!lostAt) lostAt = ms ? ms : 1;
      if (ms - lostAt > (uint32_t)(RC_SIT_DELAY_S * 1000)) motion.lock(LOCK_RC, true);
    }
    return;
  }
  lostAt = 0;
  motion.lock(LOCK_RC, false);
  if (up) rcDrove = true;

  // CH5: stand / sit, on its edges only. It arms once seen at "sit", so the robot never jumps up at power-on.
  int pos = standPos;
  if (rc.width(RC_STAND)) {
    float l = rc.lever(RC_STAND);
    if (l > 0.7f) pos = 1;
    else if (l < 0.3f) pos = -1;
  }
  if (pos == -1) rcArmed = true;
  if (standPos != 0 && pos != standPos) {
    if (pos == 1 && rcArmed) requestStand(&Serial);
    if (pos == -1) motion.sit();
  }
  standPos = pos;

  // CH6: four zones, with a little hysteresis at their edges
  if (rc.width(RC_KNOB)) {
    float k = rc.lever(RC_KNOB) * 4;
    int z = constrain((int)k, 0, 3);
    float edge = fminf(fabsf(k - 1), fminf(fabsf(k - 2), fabsf(k - 3)));
    if (z != zone && (zone < 0 || edge > 0.12f)) {
      zone = z;
      if (ZONE_GAIT[z] >= 0) motion.gait(ZONE_GAIT[z]);
    }
  }
  rcShow = zone == 0;

  float rx = rc.stick(RC_X), ry = rc.stick(RC_Y), lx = rc.stick(RC_TURN);
  if (rcShow) {   // the sticks tilt and turn the body
    in.roll = rx;
    in.pitch = ry;
    in.yaw = -lx;
    gestures(rx, ry, lx, ms);
  } else {        // right stick: forward and sideways; left stick: turn
    in.vx = ry;
    in.vy = -rx;
    in.wz = -lx;
    gestureReady = false;
  }
  if (rc.width(RC_THROTTLE)) in.height = HEIGHT_MIN + rc.lever(RC_THROTTLE) * (HEIGHT_MAX - HEIGHT_MIN);
  // sat down by itself (idle): a stick wakes it, since CH5 still says stand
  if (m == M_OFF && motion.autoSat() && rcArmed && standPos == 1 && fabsf(rx) + fabsf(ry) + fabsf(lx) > 0.5f)
    requestStand(&Serial);
}

// ------------------------------------------------------------------ the board's RGB LED
static void ledWrite(uint8_t r, uint8_t g, uint8_t b) {
  static uint32_t last = 0xFFFFFFFF;
  uint32_t v = (uint32_t)r << 16 | g << 8 | b;
  if (PIN_LED < 0 || v == last) return;
  last = v;
#if defined(ESP_ARDUINO_VERSION_MAJOR) && ESP_ARDUINO_VERSION_MAJOR >= 3
  rgbLedWrite(PIN_LED, r, g, b);
#else
  neopixelWrite(PIN_LED, r, g, b);
#endif
}

// red: won't stand (blinking: a servo board isn't answering); orange blink: hot or the battery low;
// blue blink: receiver linked but not armed; yellow blink: receiver lost; dim green: sitting; yellow: standing up
// or sitting down; green: standing; cyan: walking; purple: show mode; white: manual; white blink: bench pulses
static void led(uint32_t ms, float hot) {
  static uint32_t last = 0;
  if (ms - last < 100) return;
  last = ms;
  bool blink = (ms / 250) & 1;
  uint8_t r = 0, g = 0, b = 0, locks = motion.locks();
  bool warn = (!isnan(hot) && hot >= TEMP_WARN) || (sensors.battery() && sensors.vbat() < VBAT_WARN);
  if (locks & LOCK_FAULT) r = blink ? 40 : 0;
  else if (locks) r = 30;
  else if (!rc.link() && rcDrove) { if (blink) { r = 25; g = 20; } }
  else if (warn && blink) { r = 30; g = 10; }
  else if (servos.anyRaw()) r = g = b = (ms / 600) & 1 ? 12 : 0;
  else switch (motion.mode()) {
    case M_OFF:
      if (rc.link() && !rcArmed) b = blink ? 25 : 0;
      else g = 4;
      break;
    case M_STAND:
      if (rcShow || con.show) { r = 14; b = 20; }
      else if (motion.walking()) { g = 15; b = 15; }
      else g = 20;
      break;
    case M_MANUAL: r = g = b = 10; break;
    default: r = 20; g = 14; break;   // waking, rising, lowering
  }
  ledWrite(r, g, b);
}

// ------------------------------------------------------------------ one frame
static void frame(float dt, uint32_t ms) {
  // what stops the robot standing
  motion.lock(LOCK_FAULT, !servos.healthy());
  float hot = sensors.hottest();
  static bool heat = false, low = false;
  static uint32_t hotAt = 0;
  motion.hasTempSensors(!isnan(hot));   // none reading: a time budget instead (motion.cpp)
  if (!isnan(hot)) {
    if (hot >= TEMP_SIT) heat = true;
    else if (hot < TEMP_RESUME) heat = false;
    hotAt = ms;
  } else if (ms - hotAt > 120000) {
    heat = false;
  }
  motion.lock(LOCK_HEAT, heat);
  if (!sensors.battery()) low = false;   // on USB, for bench work
  else if (sensors.vbat() < VBAT_SIT) low = true;
  else if (sensors.vbat() > VBAT_RESUME) low = false;
  motion.lock(LOCK_BATT, low);

  // the receiver plus the console
  Inputs r = {0, 0, 0, 0, 0, 0, -1, false};
  receiver(ms, r);
  int thr = rc.width(RC_THROTTLE);
  if (con.heightSet && rc.link() && thr && abs(thr - con.heightThrottle) > 40) con.heightSet = false;
  Inputs in;
  in.vx = clampf(r.vx + con.vx, -1, 1);
  in.vy = clampf(r.vy + con.vy, -1, 1);
  in.wz = clampf(r.wz + con.wz, -1, 1);
  in.show = rcShow || con.show;
  in.roll = clampf(r.roll + con.roll, -1, 1);
  in.pitch = clampf(r.pitch + con.pitch, -1, 1);
  in.yaw = clampf(r.yaw + con.yaw, -1, 1);
  in.height = (r.height > 0 && !con.heightSet) ? r.height : con.height;
  motion.inputs(in);

  motion.update(dt);
  consoleTick(ms);
  servos.write(motion.q, motion.on);
  if (ms - lastCheck >= 1000) {
    lastCheck = ms;
    servos.check();
  }
  led(ms, hot);
}

void setup() {
  bool boards = servos.begin();   // first of all: every servo output off
  Serial.begin(115200);
  for (uint32_t t = millis(); !Serial && millis() - t < 1500;) delay(10);
  motion.begin();
  rc.begin();
  sensors.begin();
  net.begin();
  motion.hasTempSensors(sensors.count() > 0);
  if (!boards) motion.lock(LOCK_FAULT, true);
  Serial.println("\nRocky, the Quick Robo hexapod. Nothing moves until you ask: type h for the commands.");
  status(Serial);
  if (!boards) Serial.println("A servo board didn't answer: check VCC (3V3), GND, SDA (GPIO 8), SCL (GPIO 9), then scan.");
  lastFrame = micros();
}

void loop() {
  consolePoll();
  uint32_t now = micros(), period = 1000000UL / servos.hzSetting();
  if (now - lastFrame < period) {
    if (period - (now - lastFrame) > 1500) delay(1);
    return;
  }
  float dt = (now - lastFrame) / 1e6f;
  lastFrame = now;
  if (dt > 0.05f) dt = 0.05f;   // after a blocking command (clock calibration), don't leap
  frame(dt, millis());
}
