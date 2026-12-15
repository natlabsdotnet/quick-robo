// Host tests for Rocky's pure logic: kinematics against the CAD, calibration maths, every gait, the stand-up and
// sit-down sequences, emotes and poses. Build and run: ./run_tests.sh (needs g++).
#include <math.h>
#include <stdio.h>
#include <stdlib.h>

#include <algorithm>
#include <vector>

#include "../calib.h"
#include "../config.h"
#include "../gait.h"
#include "../kin.h"
#include "../motion.h"

static int fails = 0, checks = 0;
#define CHECK(cond, ...)                         \
  do {                                           \
    checks++;                                    \
    if (!(cond)) {                               \
      fails++;                                   \
      printf("FAIL %s:%d: ", __FILE__, __LINE__); \
      printf(__VA_ARGS__);                       \
      printf("\n");                              \
    }                                            \
  } while (0)

static bool near(float a, float b, float tol) { return fabsf(a - b) <= tol; }

// ---------------------------------------------------------------- support polygon
struct P2 {
  float x, y;
};
static float cross(P2 o, P2 a, P2 b) { return (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x); }
static std::vector<P2> hull(std::vector<P2> p) {
  std::sort(p.begin(), p.end(), [](P2 a, P2 b) { return a.x < b.x || (a.x == b.x && a.y < b.y); });
  std::vector<P2> h(2 * p.size());
  size_t k = 0;
  for (size_t i = 0; i < p.size(); i++) {
    while (k >= 2 && cross(h[k - 2], h[k - 1], p[i]) <= 0) k--;
    h[k++] = p[i];
  }
  for (size_t i = p.size() - 1, t = k + 1; i-- > 0;) {
    while (k >= t && cross(h[k - 2], h[k - 1], p[i]) <= 0) k--;
    h[k++] = p[i];
  }
  h.resize(k - 1);
  return h;
}
// distance from c to the polygon's nearest edge, negative when outside
static float margin(const std::vector<P2> &poly, P2 c) {
  if (poly.size() < 3) return -1;
  float m = 1e9;
  for (size_t i = 0; i < poly.size(); i++) {
    P2 a = poly[i], b = poly[(i + 1) % poly.size()];
    float l = hypotf(b.x - a.x, b.y - a.y);
    m = std::min(m, cross(a, b, c) / l);   // counter-clockwise hull: inside is positive
  }
  return m;
}

// ---------------------------------------------------------------- kinematics
static void testKinematics() {
  // the CAD's ik(r_foot, z_foot) values (hexapod/cad/src/leg.py)
  struct {
    float r, z, f, t;
  } cad[] = {{115, -100, 30.0f, -119.7f}, {165, -20, 75.8f, -120.0f}, {115, -70, 57.4f, -136.3f}};
  for (auto &c : cad)
    for (int leg = 0; leg < NLEG; leg++) {
      float a = radf(MOUNT[leg][2]);
      V3 f = v3(MOUNT[leg][0] + c.r * cosf(a), MOUNT[leg][1] + c.r * sinf(a), c.z - FEMUR_DROP);
      Angles q;
      ik(leg, f, q);
      CHECK(near(q[COXA], 0, 0.01f) && near(q[FEMUR], c.f, 0.06f) && near(q[TIBIA], c.t, 0.06f),
            "%s ik(%g,%g) = %.2f %.2f %.2f, CAD %.1f %.1f", LEG_NAME[leg], c.r, c.z, q[COXA], q[FEMUR], q[TIBIA], c.f,
            c.t);
    }
  // round trip over the workspace
  float worst = 0;
  for (int leg = 0; leg < NLEG; leg++)
    for (float c = -30; c <= 30; c += 7.5f)
      for (float f = -15; f <= 90; f += 15)
        for (float t = -145; t <= -85; t += 10) {
          Angles q = {{c, f, t}}, r;
          V3 p = fk(leg, q);
          ik(leg, p, r);
          V3 p2 = fk(leg, r);
          worst = std::max(worst, fabsf(p.x - p2.x) + fabsf(p.y - p2.y) + fabsf(p.z - p2.z));
        }
  CHECK(worst < 0.05f, "fk/ik round trip off by %.3f mm", worst);
  // directions: a left middle foot moved back swings its coxa counter-clockwise (+); the right one's clockwise
  Angles q;
  V3 h = homeFoot(LM, 100, REACH);
  ik(LM, v3(h.x - 20, h.y, h.z), q);
  CHECK(q[COXA] > 5, "LM foot back: coxa %.1f, want +", q[COXA]);
  h = homeFoot(RM, 100, REACH);
  ik(RM, v3(h.x - 20, h.y, h.z), q);
  CHECK(q[COXA] < -5, "RM foot back: coxa %.1f, want -", q[COXA]);
  // a foot raised: femur up
  h = homeFoot(LF, 100, REACH);
  Angles up;
  ik(LF, v3(h.x, h.y, h.z + 30), up);
  CHECK(up[FEMUR] > 30, "foot up 30: femur %.1f", up[FEMUR]);
  // pose maths round trip
  Pose p = {10, -7, 5, 6, -8, 11};
  V3 a = v3(120, 80, -110), b = toWalk(p, toBody(p, a));
  CHECK(near(a.x, b.x, 1e-3f) && near(a.y, b.y, 1e-3f) && near(a.z, b.z, 1e-3f), "pose round trip");
  // + pitch dips the nose: a point ahead of the body lands lower in the walking frame
  Pose pp = pose0();
  pp.pitch = 10;
  CHECK(toWalk(pp, v3(100, 0, 0)).z < -10, "pitch sign");
  Pose pr = pose0();
  pr.roll = 10;
  CHECK(toWalk(pr, v3(0, 100, 0)).z > 10, "roll sign (+ lifts the left side)");
  // the rest pose and the stand pose are inside the limits
  for (int leg = 0; leg < NLEG; leg++) {
    Angles r;
    ik(leg, homeFoot(leg, HEIGHT_REST, REACH), r);
    CHECK(jointOk(r), "%s rest pose %.1f %.1f %.1f outside the limits", LEG_NAME[leg], r[0], r[1], r[2]);
    for (float hh = HEIGHT_MIN; hh <= HEIGHT_MAX; hh += 5) {
      ik(leg, homeFoot(leg, hh, REACH), r);
      CHECK(jointOk(r), "%s standing at %.0f: %.1f %.1f %.1f", LEG_NAME[leg], hh, r[0], r[1], r[2]);
    }
  }
  printf("kinematics: stand %.1f/%.1f, rest (h %.0f) femur/tibia ", 30.0, -119.7, HEIGHT_REST);
  Angles r;
  ik(LF, homeFoot(LF, HEIGHT_REST, REACH), r);
  printf("%.1f/%.1f\n", r[FEMUR], r[TIBIA]);
}

// ---------------------------------------------------------------- calibration
static void testCalib() {
  ServoCal c = calDefault();
  CHECK(near(calPulse(c, FEMUR, 30), 1500, 0.01f), "femur fit angle -> 1500");
  CHECK(near(calPulse(c, TIBIA, -119.7f), 1500, 0.01f), "tibia fit angle -> 1500");
  CHECK(near(calPulse(c, COXA, 0), 1500, 0.01f), "coxa fit angle -> 1500");
  // femur up 45: clockwise from the horn -> the clockwise point
  CHECK(near(calPulse(c, FEMUR, 75), 1000, 0.01f), "femur +45 -> %f", calPulse(c, FEMUR, 75));
  // coxa +45 (counter-clockwise from above, the horn up) -> the counter-clockwise point
  CHECK(near(calPulse(c, COXA, 45), 2000, 0.01f), "coxa +45 -> %f", calPulse(c, COXA, 45));
  // a lopsided servo: each side its own scale
  ServoCal s = {1060, 1915, 0, CAL_BENCH};
  CHECK(calSane(s), "sane");
  CHECK(near(calPulse(s, FEMUR, 30 + 22.5f), 1500 - 220, 0.01f), "half the clockwise side");
  CHECK(near(calPulse(s, FEMUR, 30 - 22.5f), 1500 + 207.5f, 0.01f), "half the counter-clockwise side");
  for (int j = 0; j < NJOINT; j++)
    for (float a = -60; a <= 60; a += 5) {
      float deg = FIT_ANGLE[j] + a;
      CHECK(near(calAngle(s, j, calPulse(s, j, deg)), deg, 0.01f), "angle round trip j%d %.1f", j, deg);
    }
  // a trim of +2 moves the joint its + way: the femur's pulse falls (clockwise)
  s.trim = 2;
  CHECK(calPulse(s, FEMUR, 30) < 1500 - 15, "femur trim +2 -> %.1f", calPulse(s, FEMUR, 30));
  ServoCal bad = {1400, 1600, 0, 0};
  CHECK(!calSane(bad), "a 100 us side is not sane");
  ServoCal same = {1000, 1100, 0, 0};
  CHECK(!calSane(same), "both on one side is not sane");
}

// ---------------------------------------------------------------- a gait run
struct GaitStats {
  float minMargin = 1e9, worstClose = -1e9, peakRate[3] = {0, 0, 0}, slip = 0;
  int minDown = 6, clamps = 0, bad = 0;
  float dist = 0, stop = -1;
};

// Body position in the world, integrated from the gait's own speeds; checks that planted feet stay put.
static GaitStats runGait(int g, float vx, float vy, float wz, float secs, bool stopAtEnd, const char *label) {
  Motion m;
  m.begin();
  m.hasTempSensors(true);
  m.gait(g);
  Inputs in = {0, 0, 0, 0, 0, 0, HEIGHT_STAND, false};
  m.inputs(in);
  m.stand();
  const float dt = 0.02f;
  for (float t = 0; t < 7; t += dt) m.update(dt);   // wake and rise
  GaitStats st;
  CHECK(m.mode() == M_STAND, "%s: standing (mode %s)", label, MODE_NAME[m.mode()]);
  in.vx = vx; in.vy = vy; in.wz = wz;
  m.inputs(in);
  float bx = 0, by = 0, bpsi = 0;   // body in the world
  V3 world[NLEG];
  bool was[NLEG];
  Angles prev[NLEG];
  for (int i = 0; i < NLEG; i++) { prev[i] = m.q[i]; was[i] = false; }
  // stopping takes at most the slow-down (a stance) plus a cycle plus the last swing: two cycles
  float total = secs + (stopAtEnd ? 2.0f / GAITS[g].hz + 1.0f : 0), stopT = -1;
  for (float t = 0; t < total; t += dt) {
    if (stopAtEnd && t >= secs) {
      in.vx = in.vy = in.wz = 0;
      m.inputs(in);
      if (stopT < 0 && !m.gaitState().stepping()) stopT = t - secs;
    }
    int before = m.clampCount();
    m.update(dt);
    st.clamps += m.clampCount() - before;
    const Gait &G = m.gaitState();
    float cvx, cvy, cwz;
    G.current(cvx, cvy, cwz);
    // the body moves by the gait's speeds (walking frame = body frame here: no pose)
    float c = cosf(bpsi), s = sinf(bpsi);
    bx += (c * cvx - s * cvy) * dt;
    by += (s * cvx + c * cvy) * dt;
    bpsi += radf(cwz) * dt;
    c = cosf(bpsi); s = sinf(bpsi);
    std::vector<P2> down;
    int n = 0;
    for (int i = 0; i < NLEG; i++) {
      V3 f = G.foot[i];
      bool planted = !G.swing[i] && near(f.z, -(FEMUR_DROP + G.height()), 0.5f);
      V3 w = v3(bx + c * f.x - s * f.y, by + s * f.x + c * f.y, f.z);
      if (planted) {
        n++;
        down.push_back(P2{f.x, f.y});
        if (was[i]) st.slip = std::max(st.slip, hypotf(w.x - world[i].x, w.y - world[i].y));
        else world[i] = w;
      }
      was[i] = planted;
      if (!jointOk(m.q[i])) st.bad++;
      for (int j = 0; j < NJOINT; j++)
        st.peakRate[j] = std::max(st.peakRate[j], fabsf(m.q[i][j] - prev[i][j]) / dt);
      prev[i] = m.q[i];
    }
    st.minDown = std::min(st.minDown, n);
    st.minMargin = std::min(st.minMargin, margin(hull(down), P2{0, 0}));
    float w[1];
    neighbourClosing(m.q, w);
    st.worstClose = std::max(st.worstClose, w[0]);
  }
  st.dist = hypotf(bx, by);
  st.stop = stopT;
  if (stopAtEnd) {
    const Gait &G = m.gaitState();
    float far = 0;
    for (int i = 0; i < NLEG; i++) {
      V3 hm = homeFoot(i, G.height(), REACH);
      far = std::max(far, hypotf(G.foot[i].x - hm.x, G.foot[i].y - hm.y));
    }
    CHECK(!G.stepping(), "%s: stopped stepping", label);
    CHECK(far < 2.0f, "%s: feet home after stopping (%.1f mm off)", label, far);
  }
  printf("  %-26s %5.0f mm in %4.1f s, stop %3.1f s, feet down >= %d, margin %5.1f mm, close %5.1f, "
         "slip %3.1f mm, peak deg/s %3.0f %3.0f %3.0f, clamps %d\n",
         label, st.dist, secs, st.stop, st.minDown, st.minMargin, st.worstClose, st.slip, st.peakRate[0],
         st.peakRate[1], st.peakRate[2], st.clamps);
  int need = g == G_WAVE ? 5 : g == G_RIPPLE ? 4 : 3;
  CHECK(st.minDown >= need, "%s: only %d feet down", label, st.minDown);
  CHECK(st.minMargin > 30, "%s: stability margin %.1f mm", label, st.minMargin);
  CHECK(st.worstClose <= NEIGHBOUR_MAX + 0.01f, "%s: neighbours close %.1f", label, st.worstClose);
  CHECK(st.bad == 0, "%s: %d joint poses outside the limits", label, st.bad);
  CHECK(st.clamps == 0, "%s: %d clamps", label, st.clamps);
  CHECK(st.slip < 1.5f, "%s: planted feet slide %.1f mm", label, st.slip);
  CHECK(st.peakRate[0] <= 401 && st.peakRate[1] <= 401 && st.peakRate[2] <= 401, "%s: joint rate", label);
  return st;
}

static void testGaits() {
  printf("gaits (full stick unless noted):\n");
  for (int g = 0; g < NGAIT; g++) {
    char l[64];
    Gait tmp;
    tmp.reset(HEIGHT_STAND);
    float vmax = tmp.speedMax(g), secs = 8;
    snprintf(l, sizeof l, "%s forward", GAITS[g].name);
    GaitStats s = runGait(g, 1, 0, 0, secs, true, l);
    // speed: the run accelerates for one stance, so compare after that
    float ts = GAITS[g].duty / GAITS[g].hz;
    CHECK(s.dist > vmax * (secs - ts) * 0.97f && s.dist < vmax * secs * 1.03f + 60,
          "%s: walked %.0f mm, expected about %.0f", l, s.dist, vmax * secs);
    snprintf(l, sizeof l, "%s back", GAITS[g].name);
    runGait(g, -1, 0, 0, 6, true, l);
    snprintf(l, sizeof l, "%s sideways", GAITS[g].name);
    runGait(g, 0, 1, 0, 6, true, l);
    snprintf(l, sizeof l, "%s turn on the spot", GAITS[g].name);
    runGait(g, 0, 0, 1, 6, true, l);
    snprintf(l, sizeof l, "%s curve", GAITS[g].name);
    runGait(g, 1, 0.3f, -0.6f, 6, true, l);
    snprintf(l, sizeof l, "%s half speed", GAITS[g].name);
    runGait(g, 0.5f, -0.2f, 0, 5, true, l);
  }
  printf("  top speeds: ");
  Gait tmp;
  tmp.reset(HEIGHT_STAND);
  for (int g = 0; g < NGAIT; g++)
    printf("%s %.0f mm/s, %.0f deg/s;  ", GAITS[g].name, tmp.speedMax(g), tmp.yawMax(g));
  printf("\n");
}

// Sticks thrown around: random commands, reversals and stops.
static void testRandomSticks() {
  srand(7);
  for (int g = 0; g < NGAIT; g++) {
    Motion m;
    m.begin();
    m.hasTempSensors(true);
    m.gait(g);
    Inputs in = {0, 0, 0, 0, 0, 0, HEIGHT_STAND, false};
    m.inputs(in);
    m.stand();
    const float dt = 0.02f;
    for (float t = 0; t < 7; t += dt) m.update(dt);
    int bad = 0, clamps0 = m.clampCount(), downMin = 6;
    float worst = -99;
    for (int k = 0; k < 60; k++) {
      in.vx = (rand() % 201 - 100) / 100.0f;
      in.vy = (rand() % 201 - 100) / 100.0f;
      in.wz = (rand() % 201 - 100) / 100.0f;
      if (rand() % 5 == 0) in.vx = in.vy = in.wz = 0;
      in.height = HEIGHT_MIN + (rand() % 100) / 100.0f * (HEIGHT_MAX - HEIGHT_MIN);
      m.inputs(in);
      float hold = 0.2f + (rand() % 100) / 100.0f * 1.5f;
      for (float t = 0; t < hold; t += dt) {
        m.update(dt);
        int n = 0;
        for (int i = 0; i < NLEG; i++) {
          if (!jointOk(m.q[i])) bad++;
          if (!m.gaitState().swing[i]) n++;
        }
        downMin = std::min(downMin, n);
        float w[1];
        neighbourClosing(m.q, w);
        worst = std::max(worst, w[0]);
      }
    }
    printf("random sticks, %-6s: feet down >= %d, neighbours close %.1f, bad poses %d, clamps %d\n", GAITS[g].name,
           downMin, worst, bad, m.clampCount() - clamps0);
    CHECK(bad == 0 && worst <= NEIGHBOUR_MAX + 0.01f, "random sticks %s", GAITS[g].name);
    CHECK(m.clampCount() - clamps0 == 0, "random sticks %s: clamps", GAITS[g].name);
  }
}

// ---------------------------------------------------------------- standing up, sitting down, locks
static void testSequences() {
  Motion m;
  m.begin();
  m.hasTempSensors(true);
  Inputs in = {0, 0, 0, 0, 0, 0, HEIGHT_STAND, false};
  m.inputs(in);
  const float dt = 0.02f;
  CHECK(m.stand(), "stand accepted");
  CHECK(m.mode() == M_WAKE, "waking first");
  // servos come on one at a time, the robot still on its battery
  int lastOn = 0;
  float t = 0;
  for (; m.mode() == M_WAKE && t < 5; t += dt) {
    m.update(dt);
    int n = 0;
    for (int i = 0; i < NLEG; i++)
      for (int j = 0; j < NJOINT; j++) n += (m.on[i] >> j) & 1;
    CHECK(n - lastOn <= 1, "one servo at a time (%d -> %d)", lastOn, n);
    lastOn = n;
  }
  CHECK(lastOn == 18, "all 18 on after waking (%d)", lastOn);
  printf("sequences: waking took %.2f s; ", t);
  float rise = 0;
  Angles prev[NLEG];
  for (int i = 0; i < NLEG; i++) prev[i] = m.q[i];
  float peak = 0;
  for (; m.mode() == M_RISE && rise < 6; rise += dt) {
    m.update(dt);
    for (int i = 0; i < NLEG; i++) {
      CHECK(jointOk(m.q[i]), "rise pose ok");
      for (int j = 0; j < NJOINT; j++) peak = std::max(peak, fabsf(m.q[i][j] - prev[i][j]) / dt);
      prev[i] = m.q[i];
    }
  }
  printf("rising %.2f s (peak %.0f deg/s); ", rise, peak);
  CHECK(m.mode() == M_STAND, "standing after the rise");
  for (int i = 0; i < NLEG; i++)
    CHECK(near(m.q[i][COXA], 0, 0.05f) && near(m.q[i][FEMUR], 30, 0.1f) && near(m.q[i][TIBIA], -119.7f, 0.1f),
          "%s stands at the fit pose: %.2f %.2f %.2f", LEG_NAME[i], m.q[i][0], m.q[i][1], m.q[i][2]);
  // idle: the coxa servos let go after a second
  for (float s = 0; s < 1.5f; s += dt) m.update(dt);
  CHECK((m.on[LF] & 1) == 0 && (m.on[LF] & 6) == 6, "coxa off when still (on = %d)", m.on[LF]);
  // walk a bit, then sit while walking: it finishes its steps, then lowers
  in.vx = 1;
  m.inputs(in);
  for (float s = 0; s < 2; s += dt) m.update(dt);
  CHECK(m.on[LF] == 7, "coxa back on when walking");
  m.sit();
  float low = 0;
  for (; m.mode() != M_OFF && low < 10; low += dt) {
    m.update(dt);
    for (int i = 0; i < NLEG; i++) CHECK(jointOk(m.q[i]), "lowering pose ok");
  }
  printf("sitting from a walk %.2f s\n", low);
  CHECK(m.mode() == M_OFF, "off after sitting");
  for (int i = 0; i < NLEG; i++) CHECK(m.on[i] == 0, "all off");

  // a lock while standing sits it down and refuses to stand
  Motion k;
  k.begin();
  k.hasTempSensors(true);
  k.inputs(in);
  in.vx = 0;
  k.inputs(in);
  k.stand();
  for (float s = 0; s < 7; s += dt) k.update(dt);
  k.lock(LOCK_HEAT, true);
  CHECK(k.mode() == M_LOWER, "hot: lowering (%s)", MODE_NAME[k.mode()]);
  for (float s = 0; s < 5; s += dt) k.update(dt);
  CHECK(k.mode() == M_OFF, "hot: off");
  CHECK(!k.stand(), "hot: refuses to stand");
  k.lock(LOCK_HEAT, false);
  CHECK(k.stand(), "cool again: stands");

  // no temperature sensors: the time budget sits it down after BUDGET_S
  Motion b;
  b.begin();
  b.hasTempSensors(false);
  Inputs slow = in;
  slow.vx = 0.3f;   // walking, so the idle sit doesn't come first
  b.inputs(slow);
  b.stand();
  float s = 0;
  for (; s < BUDGET_S + 10 && b.mode() != M_LOWER; s += dt) b.update(dt);
  CHECK(b.mode() == M_LOWER && near(s, BUDGET_S, 0.5f), "budget: lowered after %.1f s", s);
  printf("  budget lock after %.1f s; ", s);
  b.inputs(in);
  for (s = 0; s < 400 && b.locks(); s += dt) b.update(dt);
  printf("free again after %.0f s sitting\n", s);
  CHECK(!b.locks() && s > 100, "budget comes back");

  // idle standing sits it down after IDLE_SIT_S
  Motion d;
  d.begin();
  d.hasTempSensors(true);
  d.inputs(in);
  d.stand();
  for (s = 0; s < 7; s += dt) d.update(dt);
  for (s = 0; s < IDLE_SIT_S + 2 && d.mode() == M_STAND; s += dt) d.update(dt);
  CHECK(d.mode() == M_LOWER && d.autoSat(), "idle: sits after %.0f s", s);
}

// ---------------------------------------------------------------- emotes, poses, moods
static void testEmotes() {
  const float dt = 0.02f;
  for (int e = 1; e < NEMOTE; e++) {
    Motion m;
    m.begin();
    m.hasTempSensors(true);
    Inputs in = {0, 0, 0, 0, 0, 0, HEIGHT_STAND, false};
    m.inputs(in);
    m.stand();
    for (float t = 0; t < 7; t += dt) m.update(dt);
    CHECK(m.emote(e), "emote %s accepted", EMOTE_NAME[e]);
    float t = 0, minMargin = 1e9, worst = -99, peak = 0;
    int bad = 0, c0 = m.clampCount();
    Angles prev[NLEG];
    for (int i = 0; i < NLEG; i++) prev[i] = m.q[i];
    bool started = false;
    for (; t < 10; t += dt) {
      m.update(dt);
      if (m.emoteRunning()) started = true;
      if (started && !m.emoteRunning()) break;
      // which feet are down: those whose joints still put the foot on the floor (body frame -> walking frame)
      std::vector<P2> down;
      Pose p = m.pose();
      for (int i = 0; i < NLEG; i++) {
        if (!jointOk(m.q[i])) bad++;
        for (int j = 0; j < NJOINT; j++) peak = std::max(peak, fabsf(m.q[i][j] - prev[i][j]) / dt);
        prev[i] = m.q[i];
        (void)p;
      }
      // the planted feet are fixed in the walking frame: use the gait's feet for the legs not lifted
      const Gait &G = m.gaitState();
      for (int i = 0; i < NLEG; i++) {
        bool lifted = (e == E_WAVE_L && i == LF) || (e == E_WAVE_R && i == RF) || (e == E_HELLO && (i == LF || i == RF));
        if (!lifted) down.push_back(P2{G.foot[i].x, G.foot[i].y});
      }
      // the body centre (the centre of mass, near enough) in the walking frame: the emote's shift
      // (recovered from the coxa-free part of the pose is hard; take it from the known script)
      float sx = 0, sy = 0;
      if (e == E_WAVE_L || e == E_WAVE_R) { sx = -15; sy = (e == E_WAVE_L ? -15 : 15); }
      if (e == E_HELLO) sx = -40;
      minMargin = std::min(minMargin, margin(hull(down), P2{sx, sy}));
      float w[1];
      neighbourClosing(m.q, w);
      worst = std::max(worst, w[0]);
    }
    printf("  emote %-7s %.1f s, margin %5.1f mm (lifted legs out), neighbours close %5.1f, peak %3.0f deg/s, "
           "clamps %d\n",
           EMOTE_NAME[e], t, minMargin, worst, peak, m.clampCount() - c0);
    CHECK(started && !m.emoteRunning(), "emote %s ran and ended", EMOTE_NAME[e]);
    CHECK(bad == 0, "emote %s: %d bad poses", EMOTE_NAME[e], bad);
    CHECK(worst <= NEIGHBOUR_MAX, "emote %s: neighbours %.1f", EMOTE_NAME[e], worst);
    CHECK(minMargin > 30, "emote %s: margin %.1f", EMOTE_NAME[e], minMargin);
    CHECK(m.clampCount() - c0 == 0, "emote %s: clamps", EMOTE_NAME[e]);
    // the raised pose is the CAD-checked one
    if (e == E_WAVE_L) {
      Motion w;
      w.begin();
      w.hasTempSensors(true);
      w.inputs(in);
      w.stand();
      for (float s = 0; s < 7; s += dt) w.update(dt);
      w.emote(E_WAVE_L);
      for (float s = 0; s < 2.0f; s += dt) w.update(dt);
      CHECK(near(w.q[LF][COXA], 20, 0.5f) && near(w.q[LF][FEMUR], 95, 0.5f), "wave pose %.1f %.1f %.1f",
            w.q[LF][0], w.q[LF][1], w.q[LF][2]);
    }
  }
  // show mode at the stick extremes, every height, every mood
  int bad = 0, c0 = 0, runs = 0;
  for (int mood = 0; mood < NMOOD; mood++)
    for (float h = HEIGHT_MIN; h <= HEIGHT_MAX; h += 15)
      for (int corner = 0; corner < 8; corner++) {
        Motion m;
        m.begin();
        m.hasTempSensors(true);
        Inputs in = {0, 0, 0, 0, 0, 0, h, false};
        m.inputs(in);
        m.stand();
        for (float t = 0; t < 7; t += dt) m.update(dt);
        m.mood(mood);
        in.show = true;
        in.roll = (corner & 1) ? 1 : -1;
        in.pitch = (corner & 2) ? 1 : -1;
        in.yaw = (corner & 4) ? 1 : -1;
        m.inputs(in);
        c0 = m.clampCount();
        for (float t = 0; t < 4; t += dt) {
          m.update(dt);
          for (int i = 0; i < NLEG; i++)
            if (!jointOk(m.q[i])) bad++;
        }
        bad += m.clampCount() - c0;
        runs++;
      }
  printf("  show mode: %d runs (moods x heights x stick corners), %d bad poses or clamps\n", runs, bad);
  CHECK(bad == 0, "show mode poses");
}

int main() {
  testKinematics();
  testCalib();
  testGaits();
  testRandomSticks();
  testSequences();
  testEmotes();
  printf("\n%d checks, %d failed\n", checks, fails);
  return fails ? 1 : 0;
}
