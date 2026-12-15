// The console: the same commands over USB serial and from the laptop over Wi-Fi (UDP). Type h for the list.
#include <ctype.h>

#include "app.h"

static const char HELP[] =
  "\nRocky. Servos are named LF.c LF.f LF.t (coxa, femur, tibia) ... RR.t; legs LF LM LR RF RM RR.\n"
  "Driving\n"
  "  stand | sit | x                x: every servo off at once\n"
  "  walk 1 0 0 [s]                 forward, left, turn left, each -1..1, for s seconds (default 2); stop\n"
  "  gait wave|ripple|tripod|fast\n"
  "  height 100                     mm, 80-125 (the throttle takes over once it moves)\n"
  "  emote wave|wave-r|hello|bounce|look|wiggle\n"
  "  mood neutral|happy|curious|sad|angry\n"
  "  pose 0.5 0 0 | show off        show mode: roll, pitch, yaw, each -1..1\n"
  "Status\n"
  "  st | temp | vbat [volts] | rc [live] | wifi | limits\n"
  "Bench (robot sitting)\n"
  "  scan | osc [board [Hz]] | cal 0 | cal 1 | hz 50\n"
  "  servo LF.f   then + - (10 us) ++ -- (50 us) us 1200, cw, ccw, done\n"
  "  fit [leg]    servos to 1500 us, one at a time, to put the horns on; fit off\n"
  "  trim         every leg to the standing pose; trim LF.f then + - (0.5 deg)\n"
  "  angle LF.f 45 | leg LF 0 30 -119.7 | foot LF 141 126 -115 | on LF | off LF\n"
  "  cal show | cal set LF.f 1000 2000 0 | reset cal yes\n"
  "  rc centre | rc rev 1-6 | rescan\n";

// ------------------------------------------------------------------ helpers
class LineBuf : public Print {   // collects a UDP reply; a long one goes out in several packets
 public:
  char buf[1400];
  size_t n = 0;
  size_t write(uint8_t c) override {
    if (n == sizeof buf) {
      net.reply(buf, n);
      n = 0;
    }
    buf[n++] = c;
    return 1;
  }
  size_t write(const uint8_t *s, size_t len) override {
    for (size_t i = 0; i < len; i++) write(s[i]);
    return len;
  }
};

static bool parseLeg(const char *s, int &leg) {
  if (!s || strlen(s) < 2 || (s[2] && s[2] != '.')) return false;
  for (int i = 0; i < NLEG; i++)
    if (toupper(s[0]) == LEG_NAME[i][0] && toupper(s[1]) == LEG_NAME[i][1]) {
      leg = i;
      return true;
    }
  return false;
}

static const char JOINT_LETTER[] = "cft";

static bool parseServo(const char *s, int &leg, int &j) {
  if (!parseLeg(s, leg) || strlen(s) != 4 || s[2] != '.') return false;
  const char *k = strchr(JOINT_LETTER, tolower((unsigned char)s[3]));
  if (!k || !*k) return false;
  j = k - JOINT_LETTER;
  return true;
}

static int findName(const char *s, const char *const *names, int n) {
  for (int i = 0; i < n; i++)
    if (!strcasecmp(s, names[i])) return i;
  return -1;
}

static float arg(char **tok, int n, int i, float def) { return i < n ? atof(tok[i]) : def; }

static const char *servoName(int leg, int j) {
  static char s[8];
  snprintf(s, sizeof s, "%s.%c", LEG_NAME[leg], JOINT_LETTER[j]);
  return s;
}

static bool bench() { return motion.mode() == M_OFF || motion.mode() == M_MANUAL; }

static bool needBench(Print &out) {
  if (bench()) return true;
  out.println("Sit first: bench commands work only while the robot sits (or after angle/leg/foot).");
  return false;
}

// ------------------------------------------------------------------ servos brought up one at a time
static uint32_t upMask = 0;   // bit leg*3+j: still to switch on
static bool upRaw = false;    // at 1500 us (fit), or through the motion (manual poses)
static uint32_t upNext = 0;
static bool rcLive = false;

static void bringUp(uint32_t mask, bool raw) {
  if (raw != upRaw) upMask = 0;   // a different job: drop what was left of the last
  upRaw = raw;
  upMask |= mask;
}

static void cancelBringUp() { upMask = 0; }

void consoleTick(uint32_t ms) {
  if (upMask && (int32_t)(ms - upNext) >= 0) {
    int k = __builtin_ctz(upMask);
    upMask &= ~(1u << k);
    int leg = k / 3, j = k % 3;
    if (upRaw) servos.raw(leg, j, 1500);
    else if (motion.mode() == M_MANUAL) motion.manualEnable(leg, motion.on[leg] | (1 << j));
    upNext = ms + 80;
  }
  if (con.until && (int32_t)(ms - con.until) >= 0) {
    con.vx = con.vy = con.wz = 0;
    con.until = 0;
  }
}

// ------------------------------------------------------------------ the bench selection: + and - act on it
enum SelKind { SEL_NONE, SEL_SERVO, SEL_TRIM };
static struct {
  SelKind kind = SEL_NONE;
  int leg = 0, j = 0;
  int cw = 0, ccw = 0;   // this session's measured points
} sel;

void stopAll() {
  cancelBringUp();
  servos.clearRaw();
  sel.kind = SEL_NONE;
  motion.relax();
  con.vx = con.vy = con.wz = 0;
  con.until = 0;
}

bool requestStand(Print *out) {
  if (sensors.battery() && sensors.vbat() < VBAT_STAND) {
    if (out) out->printf("Battery %.2f V: too low to stand. Charge it.\n", sensors.vbat());
    return false;
  }
  cancelBringUp();   // bench work ends
  servos.clearRaw();
  sel.kind = SEL_NONE;
  if (!motion.stand()) {
    if (out) out->printf("Won't stand: %s.\n", motion.why());
    return false;
  }
  return true;
}

static void servoReport(Print &out) {
  out.printf("%s: %.0f us\n", servoName(sel.leg, sel.j), servos.rawUs(sel.leg, sel.j));
}

static void saveServoPoints(Print &out) {
  ServoCal c = servos.cal[sel.leg][sel.j];
  c.cw = sel.cw;
  c.ccw = sel.ccw;
  if (!calSane(c)) {
    out.printf("%s: cw %d, ccw %d don't make sense (each 250-900 us from 1500, on opposite sides). Not saved; "
               "measure again.\n", servoName(sel.leg, sel.j), sel.cw, sel.ccw);
    return;
  }
  c.flags |= CAL_BENCH;
  servos.cal[sel.leg][sel.j] = c;
  servos.saveCal();
  out.printf("%s saved: 45 deg clockwise at %d us, counter-clockwise at %d us (%.1f and %.1f us per degree).\n",
             servoName(sel.leg, sel.j), c.cw, c.ccw, fabsf(1500 - c.cw) / 45, fabsf(c.ccw - 1500) / 45);
}

static void nudge(int sign, bool big, char **tok, int n, Print &out) {
  if (sel.kind == SEL_SERVO) {
    float step = n > 1 ? fabsf(atof(tok[1])) : (big ? 50 : 10);
    float us = servos.rawUs(sel.leg, sel.j);
    if (us <= 0) us = 1500;
    servos.raw(sel.leg, sel.j, us + sign * step);
    servoReport(out);
  } else if (sel.kind == SEL_TRIM) {
    float step = n > 1 ? fabsf(atof(tok[1])) : (big ? 2.0f : 0.5f);
    ServoCal &c = servos.cal[sel.leg][sel.j];
    c.trim = clampf(c.trim + sign * step, -10, 10);
    c.flags |= CAL_TRIM;
    servos.saveCal();
    out.printf("%s trim %+.1f deg (saved)\n", servoName(sel.leg, sel.j), c.trim);
  } else {
    out.println("Pick one first: servo LF.f (bench pulses) or trim LF.f (on the robot).");
  }
}

// ------------------------------------------------------------------ status
void status(Print &out) {
  Mode m = motion.mode();
  const Gait &g = motion.gaitState();
  out.printf("%s", MODE_NAME[m]);
  if (m == M_STAND) {
    out.printf(", %s gait%s, height %.0f mm", GAITS[g.stepping() ? g.active() : g.selected()].name,
               motion.walking() ? " (walking)" : "", motion.height());
    if (motion.emoteRunning()) out.printf(", emote %s", EMOTE_NAME[motion.emoteRunning()]);
  }
  if (motion.moodNow()) out.printf(", mood %s", MOOD_NAME[motion.moodNow()]);
  if (motion.autoSat()) out.print(" (sat down by itself: idle)");
  out.println();
  uint8_t l = motion.locks();
  if (l) {
    out.print("Won't stand:");
    if (l & LOCK_FAULT) out.print(" a servo board isn't answering;");
    if (l & LOCK_HEAT) out.print(" servos too hot;");
    if (l & LOCK_BATT) out.print(" battery low (charge it);");
    if (l & LOCK_BUDGET) out.print(" resting the servos (no temperature sensors);");
    if (l & LOCK_RC) out.print(" receiver signal lost;");
    out.println();
  }
  if (sensors.battery()) out.printf("Battery %.2f V", sensors.vbat());
  else out.print("No battery (USB power only)");
  float hot = sensors.hottest();
  if (sensors.count() == 0) out.printf("; no temperature sensors: a time budget instead, %.0f of %.0f s used\n",
                                       motion.budget(), BUDGET_S);
  else if (isnan(hot)) out.printf("; %d temperature sensors, none reading\n", sensors.count());
  else out.printf("; hottest servo %.1f C (%d sensors)\n", hot, sensors.count());
  if (!rc.everSeen()) out.println("Receiver: no signal yet");
  else {
    out.printf("Receiver: %s", rc.link() ? (rcArmed ? "linked, armed" : "linked, not armed (turn CH5 to sit)")
                                         : "signal lost");
    out.print(", CH1-6 us:");
    for (int i = 0; i < NRC; i++) out.printf(" %d", rc.width(i));
    out.println();
  }
  out.printf("Servo boards: front %s, rear %s; frames %.1f Hz; clocks %.3f MHz%s, %.3f MHz%s\n",
             servos.ok(0) ? "ok" : "MISSING", servos.ok(1) ? "ok" : "MISSING", servos.frameHz(), servos.osc(0) / 1e6,
             servos.oscSaved(0) ? "" : " (not calibrated)", servos.osc(1) / 1e6,
             servos.oscSaved(1) ? "" : " (not calibrated)");
  net.info(out);
}

static void rcReport(Print &out) {
  if (!rc.everSeen() && !rc.link()) {
    out.println("Receiver: no pulses yet. Is it bound, powered (5 V) and wired to GPIO 5, 6, 7, 15, 16, 17?");
    return;
  }
  static const char *names[NRC] = {"strafe", "forward", "height", "turn", "stand", "knob"};
  for (int i = 0; i < NRC; i++)
    out.printf("CH%d %-7s %4d us%s  ", i + 1, names[i], rc.width(i), rc.reversed(i) ? " (rev)" : "");
  int f = 0;
  for (int i = 0; i < NRC && !f; i++) f = rc.frameUs(i);
  out.printf("| %s%s", rc.link() ? "linked" : "LOST", rcArmed ? ", armed" : "");
  if (f) out.printf(", a frame every %.1f ms", f / 1000.0f);
  out.println();
}

static void calShow(Print &out) {
  out.println("Calibration (paste these lines back to restore it):");
  for (int i = 0; i < NLEG; i++)
    for (int j = 0; j < NJOINT; j++) {
      const ServoCal &c = servos.cal[i][j];
      out.printf("cal set %s %d %d %.1f   # board %d ch %d%s%s\n", servoName(i, j), c.cw, c.ccw, c.trim,
                 SERVO_BOARD[i], SERVO_CH[i][j], (c.flags & CAL_BENCH) ? ", measured" : ", default",
                 (c.flags & CAL_TRIM) ? ", trimmed" : "");
    }
}

// ------------------------------------------------------------------ commands
void command(char *line, Print &out) {
  char *tok[8];
  int n = 0;
  for (char *p = strtok(line, " \t,"); p && n < 8; p = strtok(NULL, " \t,")) tok[n++] = p;
  if (!n) return;
  rcLive = false;
  char *c = tok[0];
  for (char *p = c; *p; p++) *p = tolower((unsigned char)*p);
  int leg = 0, j = 0;

  if (!strcmp(c, "h") || !strcmp(c, "?") || !strcmp(c, "help")) { out.print(HELP); return; }
  if (!strcmp(c, "st") || !strcmp(c, "status")) { status(out); return; }

  // ---------------------------------------------------------------- driving
  if (!strcmp(c, "stand")) {
    // the transmitter switched off on purpose: whoever types stand takes over from it
    if (!rc.link()) motion.lock(LOCK_RC, false);
    if (requestStand(&out)) out.println("Standing up.");
    return;
  }
  if (!strcmp(c, "sit")) {
    cancelBringUp();
    servos.clearRaw();
    con.vx = con.vy = con.wz = 0;
    motion.sit();
    out.println("Sitting down.");
    return;
  }
  if (!strcmp(c, "x") || !strcmp(c, "relax")) {
    stopAll();
    out.println("All servos off.");
    return;
  }
  if (!strcmp(c, "stop")) {
    con.vx = con.vy = con.wz = 0;
    con.until = 0;
    out.println("Stopping.");
    return;
  }
  if (!strcmp(c, "walk")) {
    if (motion.mode() != M_STAND) { out.println("walk: not standing (stand first)."); return; }
    float s = clampf(arg(tok, n, 4, 2), 0, 10);
    con.vx = clampf(arg(tok, n, 1, 0), -1, 1);
    con.vy = clampf(arg(tok, n, 2, 0), -1, 1);
    con.wz = clampf(arg(tok, n, 3, 0), -1, 1);
    con.until = millis() + (uint32_t)(s * 1000) + 1;
    if (s <= 0) con.vx = con.vy = con.wz = 0;
    out.printf("Walking %.2f %.2f %.2f for %.1f s\n", con.vx, con.vy, con.wz, s);
    return;
  }
  if (!strcmp(c, "gait")) {
    int g = -1;
    for (int i = 0; n > 1 && i < NGAIT; i++)
      if (!strcasecmp(tok[1], GAITS[i].name)) g = i;
    if (g < 0) { out.println("gait wave|ripple|tripod|fast"); return; }
    motion.gait(g);
    out.printf("Gait %s: up to %.0f mm/s (from the next start)\n", GAITS[g].name, motion.gaitState().speedMax(g));
    return;
  }
  if (!strcmp(c, "height")) {
    if (n < 2) { out.printf("Height %.0f mm\n", motion.height()); return; }
    con.height = clampf(atof(tok[1]), HEIGHT_MIN, HEIGHT_MAX);
    con.heightSet = true;
    con.heightThrottle = rc.width(RC_THROTTLE);
    out.printf("Height %.0f mm\n", con.height);
    return;
  }
  if (!strcmp(c, "emote")) {
    int e = n > 1 ? findName(tok[1], EMOTE_NAME, NEMOTE) : -1;
    if (e <= 0) { out.println("emote wave|wave-r|hello|bounce|look|wiggle"); return; }
    if (motion.emote(e)) out.printf("Emote %s\n", EMOTE_NAME[e]);
    else out.println("emote: only while standing, one at a time.");
    return;
  }
  if (!strcmp(c, "mood")) {
    int m = n > 1 ? findName(tok[1], MOOD_NAME, NMOOD) : -1;
    if (m < 0) { out.println("mood neutral|happy|curious|sad|angry"); return; }
    motion.mood(m);
    out.printf("Mood %s\n", MOOD_NAME[m]);
    return;
  }
  if (!strcmp(c, "pose")) {
    con.show = true;
    con.roll = clampf(arg(tok, n, 1, 0), -1, 1);
    con.pitch = clampf(arg(tok, n, 2, 0), -1, 1);
    con.yaw = clampf(arg(tok, n, 3, 0), -1, 1);
    out.printf("Show mode: roll %.2f, pitch %.2f, yaw %.2f\n", con.roll, con.pitch, con.yaw);
    return;
  }
  if (!strcmp(c, "show")) {
    con.show = n > 1 && !strcasecmp(tok[1], "on");
    if (!con.show) con.roll = con.pitch = con.yaw = 0;
    out.printf("Show mode %s\n", con.show ? "on" : "off");
    return;
  }

  // ---------------------------------------------------------------- status
  if (!strcmp(c, "temp")) {
    if (!sensors.count()) { out.println("No temperature sensors found (rescan after plugging them in)."); return; }
    for (int i = 0; i < sensors.count(); i++) {
      char id[17];
      sensors.romId(i, id);
      float t = sensors.temp(i);
      if (isnan(t)) out.printf("  %d  %s  not reading\n", i + 1, id);
      else out.printf("  %d  %s  %.1f C\n", i + 1, id, t);
    }
    out.printf("Sits down at %.0f C, stands again below %.0f C.\n", TEMP_SIT, TEMP_RESUME);
    return;
  }
  if (!strcmp(c, "vbat")) {
    if (n > 1) {
      float meter = atof(tok[1]), now = sensors.vbat();
      if (meter < 6 || meter > 17 || now < 3) { out.println("vbat: give the meter's reading in volts, battery on."); return; }
      sensors.setVbatRatio(sensors.vbatRatio() * meter / now);
    }
    out.printf("Battery %.2f V (divider ratio %.3f)%s\n", sensors.vbat(), sensors.vbatRatio(),
               sensors.battery() ? "" : ": no battery, USB power only");
    return;
  }
  if (!strcmp(c, "rc")) {
    if (n > 1 && !strcasecmp(tok[1], "live")) {
      if (&out != &Serial) { out.println("rc live streams on the serial console; here, type rc."); return; }
      rcLive = true;   // serial only; any line stops it
      return;
    }
    if (n > 1 && (!strcasecmp(tok[1], "centre") || !strcasecmp(tok[1], "center"))) {
      rc.centre();
      out.printf("Stick centres saved: CH1 %d, CH2 %d, CH4 %d us\n", rc.centreOf(RC_X), rc.centreOf(RC_Y),
                 rc.centreOf(RC_TURN));
      return;
    }
    if (n > 2 && !strcasecmp(tok[1], "rev")) {
      int ch = atoi(tok[2]);
      if (ch < 1 || ch > NRC) { out.println("rc rev 1-6"); return; }
      rc.reverse(ch - 1);
      out.printf("CH%d %s\n", ch, rc.reversed(ch - 1) ? "reversed" : "normal");
      return;
    }
    rcReport(out);
    return;
  }
  if (!strcmp(c, "wifi")) { net.info(out); return; }
  if (!strcmp(c, "limits")) {
    out.printf("Coxa %.0f..%.0f; femur %.0f..%.0f (%.0f at |coxa| >= 30); tibia %.0f..%.0f (%.0f with the femur at "
               "+10 or lower); side neighbours close by at most %.0f deg together.\n",
               COXA_MIN, COXA_MAX, FEMUR_MIN, FEMUR_MAX, FEMUR_MAX_SIDE, TIBIA_MIN, TIBIA_MAX, TIBIA_MIN_LOW,
               NEIGHBOUR_MAX);
    return;
  }
  if (!strcmp(c, "rescan")) {
    sensors.rescan();
    out.println("Looking for temperature sensors again (temp in a second).");
    return;
  }

  // ---------------------------------------------------------------- bench
  if (!strcmp(c, "scan")) { Servos::scan(out); return; }
  if (!strcmp(c, "osc")) {
    if (n > 2) {
      if (!needBench(out)) return;
      int b = atoi(tok[1]);
      uint32_t hz = strtoul(tok[2], NULL, 10);
      if ((b != 0 && b != 1) || !servos.setOsc(b, hz)) { out.println("osc 0|1 25300000 (Hz, 20-30 MHz)"); return; }
    }
    for (int b = 0; b < 2; b++)
      out.printf("Board %d (%s, 0x%02X): clock %.3f MHz%s\n", b, b ? "rear" : "front", PCA_ADDR[b],
                 servos.osc(b) / 1e6, servos.oscSaved(b) ? " (calibrated)" : " (not calibrated: cal)");
    return;
  }
  if (!strcmp(c, "hz")) {
    if (n > 1) {
      if (!needBench(out)) return;
      if (!servos.setHz(atoi(tok[1]))) { out.println("hz 40-100. MG996Rs are analog: faster frames make more heat."); return; }
    }
    out.printf("Frames %.1f Hz (setting %d)\n", servos.frameHz(), servos.hzSetting());
    return;
  }
  if (!strcmp(c, "cal")) {
    if (n > 1 && (!strcmp(tok[1], "0") || !strcmp(tok[1], "1"))) {
      if (!needBench(out)) return;
      stopAll();
      servos.calibrateClock(atoi(tok[1]), out);
      return;
    }
    if (n > 1 && !strcasecmp(tok[1], "show")) { calShow(out); return; }
    if (n > 5 && !strcasecmp(tok[1], "set") && parseServo(tok[2], leg, j)) {
      ServoCal s = servos.cal[leg][j];
      s.cw = atoi(tok[3]);
      s.ccw = atoi(tok[4]);
      s.trim = clampf(atof(tok[5]), -10, 10);
      if (!calSane(s)) { out.printf("%s: %d / %d don't make sense; not set\n", tok[2], s.cw, s.ccw); return; }
      ServoCal d = calDefault();
      s.flags = (s.cw != d.cw || s.ccw != d.ccw ? CAL_BENCH : 0) | (s.trim != 0 ? CAL_TRIM : 0);
      servos.cal[leg][j] = s;
      servos.saveCal();
      out.printf("%s set\n", servoName(leg, j));
      return;
    }
    out.println("cal 0 | cal 1 (a board's clock) | cal show | cal set LF.f 1000 2000 0");
    return;
  }
  if (!strcmp(c, "reset")) {
    if (n > 2 && !strcasecmp(tok[1], "cal") && !strcasecmp(tok[2], "yes")) {
      servos.resetCal();
      out.println("Every servo back to the default calibration (1000 / 2000 us, no trim).");
    } else {
      out.println("reset cal yes: forget every servo's calibration and trim");
    }
    return;
  }
  if (!strcmp(c, "servo")) {
    if (n < 2 || !parseServo(tok[1], leg, j)) { out.println("servo LF.f (LF LM LR RF RM RR, .c .f .t)"); return; }
    if (!needBench(out)) return;
    if (sel.kind == SEL_SERVO && (sel.leg != leg || sel.j != j)) servos.raw(sel.leg, sel.j, 0);
    sel.kind = SEL_SERVO;
    sel.leg = leg;
    sel.j = j;
    sel.cw = sel.ccw = 0;
    servos.raw(leg, j, 1500);
    out.printf("%s (%s board, channel %d): 1500 us. Line a protractor's 0 up with the horn. Then + - ++ -- or us N "
               "until it points 45 deg clockwise, seen from the horn: cw. Then 45 deg the other way: ccw. done to "
               "finish.\n",
               servoName(leg, j), SERVO_BOARD[leg] ? "rear" : "front", SERVO_CH[leg][j]);
    return;
  }
  if (!strcmp(c, "+") || !strcmp(c, "-") || !strcmp(c, "++") || !strcmp(c, "--")) {
    nudge(c[0] == '+' ? 1 : -1, c[1] != 0, tok, n, out);
    return;
  }
  if (!strcmp(c, "us")) {
    if (sel.kind != SEL_SERVO || n < 2) { out.println("us N: after servo LF.f"); return; }
    servos.raw(sel.leg, sel.j, atof(tok[1]));
    servoReport(out);
    return;
  }
  if (!strcmp(c, "cw") || !strcmp(c, "ccw")) {
    if (sel.kind != SEL_SERVO) { out.println("cw / ccw: after servo LF.f"); return; }
    int us = (int)lroundf(servos.rawUs(sel.leg, sel.j));
    if (c[1] == 'w') sel.cw = us;
    else sel.ccw = us;
    out.printf("%s: 45 deg %s at %d us\n", servoName(sel.leg, sel.j), c[1] == 'w' ? "clockwise" : "counter-clockwise",
               us);
    if (sel.cw && sel.ccw) saveServoPoints(out);
    else out.printf("Now the other way: %s\n", sel.cw ? "ccw" : "cw");
    return;
  }
  if (!strcmp(c, "done")) {
    if (sel.kind == SEL_SERVO) servos.raw(sel.leg, sel.j, 0);
    sel.kind = SEL_NONE;
    out.println("Done.");
    return;
  }
  if (!strcmp(c, "fit")) {
    if (n > 1 && !strcasecmp(tok[1], "off")) {
      cancelBringUp();
      servos.clearRaw();
      out.println("Fit off: those servos are limp again.");
      return;
    }
    if (!needBench(out)) return;
    uint32_t mask = 0;
    if (n > 1) {
      if (!parseLeg(tok[1], leg)) { out.println("fit [LF..RR]"); return; }
      mask = 7u << (3 * leg);
    } else {
      mask = (1u << (3 * NLEG)) - 1;
    }
    motion.relax();
    sel.kind = SEL_NONE;
    bringUp(mask, true);
    out.println("Servos to 1500 us, one at a time. Push each horn on at the standing pose (coxa straight out, femur "
                "up 30 deg, tibia straight down), on the closest spline step. fit off when done.");
    return;
  }
  if (!strcmp(c, "trim")) {
    if (n > 1 && parseServo(tok[1], leg, j)) {
      if (motion.mode() != M_MANUAL) { out.println("Type trim first: every leg goes to the standing pose."); return; }
      sel.kind = SEL_TRIM;
      sel.leg = leg;
      sel.j = j;
      out.printf("%s trim %+.1f deg: + and - move it 0.5 deg (++ -- 2 deg). Saved as you go.\n", servoName(leg, j),
                 servos.cal[leg][j].trim);
      return;
    }
    if (n > 1 && !strcasecmp(tok[1], "save")) { servos.saveCal(); out.println("Saved."); return; }
    if (!needBench(out)) return;
    servos.clearRaw();
    Angles stand = {{FIT_ANGLE[0], FIT_ANGLE[1], FIT_ANGLE[2]}};
    motion.manualPose(stand);
    uint32_t mask = 0;
    for (int i = 0; i < NLEG; i++)
      for (int k = 0; k < NJOINT; k++)
        if (!(motion.on[i] & (1 << k))) mask |= 1u << (3 * i + k);
    bringUp(mask, false);
    out.println("Body on a box, feet free. Every leg goes to the standing pose, one servo at a time: coxa straight "
                "out, femur up 30 deg (the knee 40 mm above the femur's pivot), tibia straight down (the tip right "
                "under the knee). Pick a joint with trim LF.f, then + and -.");
    return;
  }
  if (!strcmp(c, "angle") || !strcmp(c, "leg") || !strcmp(c, "foot") || !strcmp(c, "on") || !strcmp(c, "off")) {
    bool angle = c[0] == 'a';
    if (n < 2 || !(angle ? parseServo(tok[1], leg, j) : parseLeg(tok[1], leg))) {
      out.println("angle LF.f 45 | leg LF 0 30 -119.7 | foot LF 141 126 -115 | on LF | off LF");
      return;
    }
    if (!needBench(out)) return;
    servos.clearRaw();
    if (!strcmp(c, "off")) {
      upMask &= ~(7u << (3 * leg));
      motion.manualEnable(leg, 0);
      out.printf("%s off\n", LEG_NAME[leg]);
      return;
    }
    if (angle) {
      if (n < 3) { out.println("angle LF.f 45"); return; }
      motion.manualJoint(leg, j, atof(tok[2]));
    } else if (c[0] == 'l') {
      if (n < 5) { out.println("leg LF 0 30 -119.7 (coxa femur tibia)"); return; }
      Angles a = {{(float)atof(tok[2]), (float)atof(tok[3]), (float)atof(tok[4])}};
      motion.manualLeg(leg, a);
    } else if (c[0] == 'f') {
      if (n < 5) { out.println("foot LF x y z (body frame, mm)"); return; }
      motion.manualFoot(leg, v3(atof(tok[2]), atof(tok[3]), atof(tok[4])));
    } else {
      motion.manual();
    }
    uint32_t mask = angle ? 1u << (3 * leg + j) : 7u << (3 * leg);
    for (int k = 0; k < NJOINT; k++)
      if (motion.on[leg] & (1 << k)) mask &= ~(1u << (3 * leg + k));
    bringUp(mask, false);
    out.printf("%s (manual; the legs move at 60 deg/s)\n", LEG_NAME[leg]);
    return;
  }
  out.println("? Type h for the commands.");
}

// ------------------------------------------------------------------ input
static char sline[128];
static int slen = 0;
static uint32_t lastChar = 0, lastLive = 0;
static bool sawEol = false;

void consolePoll() {
  while (Serial.available()) {
    char k = Serial.read();
    lastChar = millis();
    if (k == '\r' || k == '\n') {
      sawEol = true;
      if (slen) {
        sline[slen] = 0;
        slen = 0;
        command(sline, Serial);
      }
    } else if (slen < (int)sizeof sline - 1) {
      sline[slen++] = k;
    }
  }
  // the Serial Monitor set to "No line ending": run the line after a short pause
  if (!sawEol && slen && millis() - lastChar > 500) {
    sline[slen] = 0;
    slen = 0;
    command(sline, Serial);
  }
  char u[128];
  for (int i = 0; i < 8 && net.poll(u, sizeof u); i++) {
    LineBuf out;
    command(u, out);
    net.reply(out.buf, out.n);
  }
  if (rcLive && millis() - lastLive > 200) {
    lastLive = millis();
    rcReport(Serial);
  }
}
