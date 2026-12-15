#include "motion.h"

#include "config.h"

const char *const MODE_NAME[] = {"off", "waking", "rising", "standing", "lowering", "resting", "manual"};
const char *const EMOTE_NAME[NEMOTE] = {"none", "wave", "wave-r", "hello", "bounce", "look", "wiggle"};
const char *const MOOD_NAME[NMOOD] = {"neutral", "happy", "curious", "sad", "angry"};

static const float T_WAKE_STEP = 0.08f;   // s between servos switching on (18 servos: 1.4 s)
static const float T_SETTLE = 0.4f;
static const float T_RISE = 3.5f;         // stand up slowly: a 2 s rise draws ~23 A (reality check)
static const float T_LOWER = 2.5f;
static const float T_REST = 0.6f;
static const float SLEW = 400.0f;         // deg/s: a little above an MG996R's no-load speed
static const float MANUAL_SPEED = 60.0f;  // deg/s for console moves
static const float POSE_RATE = 30.0f;     // deg/s
static const float SHIFT_RATE = 60.0f;    // mm/s
static const uint8_t ALL = 7;
static const int WAKE_ORDER[NLEG] = {LF, RR, LM, RF, LR, RM};
// the battery hangs 64 mm below the femur axis; keep its corners this far off the floor when posing
static const float BATT_BELOW = 64.0f, BATT_HALF_X = 54.0f, BATT_HALF_Y = 17.5f, CLEAR = 6.0f;

static float approach(float v, float t, float step) { return v < t ? fminf(v + step, t) : fmaxf(v - step, t); }

static Pose moodPose(int m) {
  Pose p = pose0();
  switch (m) {
    case MOOD_HAPPY: p.z = 8; p.pitch = -4; break;
    case MOOD_CURIOUS: p.roll = 8; p.pitch = -5; p.yaw = 6; break;
    case MOOD_SAD: p.z = -18; p.pitch = 6; break;
    case MOOD_ANGRY: p.z = 12; p.pitch = 6; break;
    default: break;
  }
  return p;
}

static const char *lockWhy(uint8_t l) {
  if (l & LOCK_FAULT) return "servo boards not answering";
  if (l & LOCK_HEAT) return "servos too hot";
  if (l & LOCK_BATT) return "battery low";
  if (l & LOCK_BUDGET) return "resting the servos (no temperature sensors: 60 s on per 5 min)";
  if (l & LOCK_RC) return "receiver signal lost";
  return "";
}

void Motion::begin() {
  gait_.reset(HEIGHT_STAND);
  h_ = HEIGHT_REST;
  for (int i = 0; i < NLEG; i++) {
    ik(i, homeFoot(i, HEIGHT_REST, REACH), q[i]);
    out_[i] = target_[i] = q[i];
    on[i] = 0;
  }
  setMode(M_OFF);
}

void Motion::setMode(Mode m) {
  mode_ = m;
  t_ = 0;
}

bool Motion::stand() {
  if (locks_) {
    why_ = lockWhy(locks_);
    return false;
  }
  autoSat_ = false;
  switch (mode_) {
    case M_OFF:
    case M_MANUAL:
      for (int i = 0; i < NLEG; i++) on[i] = 0;
      setMode(M_WAKE);
      break;
    case M_LOWER:
    case M_REST:                               // back up from wherever it got to
      if (gait_.stepping()) return true;       // still finishing its steps: it stays up
      h0_ = h_;
      h1_ = clampf(in_.height, HEIGHT_MIN, HEIGHT_MAX);
      gait_.reset(h0_);
      setMode(M_RISE);
      break;
    default:
      break;
  }
  return true;
}

void Motion::sit() {
  emoteWait_ = E_NONE;
  switch (mode_) {
    case M_STAND:
      h0_ = gait_.height();
      setMode(M_LOWER);
      break;
    case M_RISE:
      h0_ = h_;
      setMode(M_LOWER);
      break;
    case M_WAKE:     // still on the battery
    case M_MANUAL:
      relax();
      break;
    default:
      break;
  }
}

void Motion::relax() {
  for (int i = 0; i < NLEG; i++) on[i] = 0;
  emote_ = emoteWait_ = E_NONE;
  setMode(M_OFF);
}

bool Motion::emote(int e) {
  if (e <= E_NONE || e >= NEMOTE || mode_ != M_STAND || locks_ || emote_ != E_NONE) return false;
  emoteWait_ = e;   // starts once the feet have stopped
  idle_ = 0;
  return true;
}

void Motion::mood(int m) {
  if (m < 0 || m >= NMOOD) return;
  mood_ = m;
  idle_ = 0;
  if (m == MOOD_HAPPY) emote(E_BOUNCE);
}

void Motion::lock(uint8_t bits, bool set) {
  uint8_t before = locks_;
  locks_ = set ? (locks_ | bits) : (locks_ & ~bits);
  if (set && (bits & ~before)) {
    why_ = lockWhy(bits);
    if (bits & LOCK_FAULT) relax();
    else if (mode_ == M_STAND || mode_ == M_RISE || mode_ == M_WAKE) sit();
  }
}

void Motion::legsFromFeet(const V3 feet[NLEG], const Pose &p) {
  for (int i = 0; i < NLEG; i++) {
    if (!ik(i, toBody(p, feet[i]), q[i])) clamps_++;
    if (clampJoints(q[i])) clamps_++;
  }
  clamps_ += enforceNeighbours(q);
}

void Motion::slew(float dt, float rate) {
  float step = rate * dt;
  for (int i = 0; i < NLEG; i++)
    for (int j = 0; j < NJOINT; j++) {
      if (on[i] & (1 << j)) out_[i][j] = approach(out_[i][j], q[i][j], step);
      else out_[i][j] = q[i][j];   // off: it jumps there when it comes on
      q[i][j] = out_[i][j];
    }
}

// ------------------------------------------------------------------ manual (console)
void Motion::manual() {
  if (mode_ != M_MANUAL) {
    for (int i = 0; i < NLEG; i++) target_[i] = q[i];
    emote_ = emoteWait_ = E_NONE;
    setMode(M_MANUAL);
  }
}
void Motion::manualJoint(int leg, int j, float deg) {
  manual();
  target_[leg][j] = deg;
}
void Motion::manualLeg(int leg, const Angles &a) {
  manual();
  target_[leg] = a;
}
void Motion::manualFoot(int leg, V3 f) {
  manual();
  Angles a;
  ik(leg, f, a);
  clampJoints(a);
  target_[leg] = a;
}
void Motion::manualPose(const Angles &a) {
  manual();
  for (int i = 0; i < NLEG; i++) target_[i] = a;
}

// ------------------------------------------------------------------ emotes
// Each gives a body pose to add, a lift (mm) for feet that leave the ground, and joint poses that the
// raised legs blend toward (weight 0..1).
static float ramp(float t, float a, float b) { return smooth01((t - a) / (b - a)); }
static float window(float t, float a, float b, float c, float d) { return ramp(t, a, b) * (1 - ramp(t, c, d)); }

void Motion::emoteUpdate(float dt, Pose &ep, float lift[NLEG], float wq[NLEG], Angles eq[NLEG]) {
  et_ += dt;
  float t = et_, end = 0;
  switch (emote_) {
    case E_WAVE_L:
    case E_WAVE_R: {
      int leg = emote_ == E_WAVE_L ? LF : RF;
      float side = emote_ == E_WAVE_L ? 1.0f : -1.0f;
      float ws = window(t, 0.0f, 0.6f, 5.4f, 6.0f);   // the body leans away from the waving leg
      ep.x = -15 * ws;
      ep.y = -15 * side * ws;
      lift[leg] = 30 * window(t, 0.6f, 1.0f, 5.0f, 5.4f);
      wq[leg] = window(t, 1.0f, 1.8f, 4.2f, 5.0f);
      float osc = (t > 1.8f && t < 4.2f) ? 13 * sinf(2 * (float)M_PI * 1.25f * (t - 1.8f)) : 0;
      eq[leg][COXA] = 20 * side;                      // the CAD-checked wave pose: (+-20, 95, -90)
      eq[leg][FEMUR] = 95;
      eq[leg][TIBIA] = -94 + osc;
      end = 6.0f;
      break;
    }
    case E_HELLO: {                                   // both front legs up, the weight on the other four
      float ws = window(t, 0.0f, 0.8f, 5.6f, 6.4f);
      ep.x = -40 * ws;                                // the body back, behind the middle feet
      float l = 30 * window(t, 0.8f, 1.2f, 5.2f, 5.6f), w = window(t, 1.2f, 2.2f, 4.2f, 5.2f);
      float osc = (t > 2.2f && t < 4.2f) ? 10 * sinf(2 * (float)M_PI * (t - 2.2f)) : 0;
      lift[LF] = lift[RF] = l;
      wq[LF] = wq[RF] = w;
      eq[LF][COXA] = 10;  eq[LF][FEMUR] = 95; eq[LF][TIBIA] = -94 + osc;
      eq[RF][COXA] = -10; eq[RF][FEMUR] = 95; eq[RF][TIBIA] = -94 - osc;
      end = 6.4f;
      break;
    }
    case E_BOUNCE:
      ep.z = 12 * sinf(2 * (float)M_PI * 1.5f * t) * window(t, 0, 0.3f, 2.1f, 2.4f);
      end = 2.4f;
      break;
    case E_LOOK:
      ep.yaw = 14 * (ramp(t, 0, 0.8f) - 2 * ramp(t, 1.2f, 2.4f) + ramp(t, 2.8f, 3.6f));
      ep.pitch = -4 * window(t, 0, 0.8f, 2.8f, 3.6f);
      end = 3.6f;
      break;
    case E_WIGGLE: {
      float env = window(t, 0, 0.5f, 2.9f, 3.4f), a = 2 * (float)M_PI * 0.7f * t;
      ep.roll = 7 * sinf(a) * env;
      ep.pitch = 7 * cosf(a) * env;
      end = 3.4f;
      break;
    }
    default:
      break;
  }
  if (t >= end) emote_ = E_NONE;
}

// ------------------------------------------------------------------ standing and walking
static bool liftsLegs(int e) { return e == E_WAVE_L || e == E_WAVE_R || e == E_HELLO; }

bool Motion::fits(const V3 feet[NLEG], const Pose &p) const {
  Angles t[NLEG];
  for (int i = 0; i < NLEG; i++)
    if (!ik(i, toBody(p, feet[i]), t[i]) || !jointOk(t[i])) return false;
  float w[1];
  return neighbourClosing(t, w) == 0;
}

// k of the pose, the battery still kept off the floor
Pose Motion::scaled(const Pose &p, float k, float h) const {
  Pose s = {p.x * k, p.y * k, p.z * k, p.roll * k, p.pitch * k, p.yaw * k};
  float tilt = BATT_HALF_X * fabsf(sinf(radf(s.pitch))) + BATT_HALF_Y * fabsf(sinf(radf(s.roll)));
  s.z = clampf(s.z, BATT_BELOW + CLEAR + tilt - h, HEIGHT_MAX + 12 - h);
  return s;
}

void Motion::standUpdate(float dt) {
  bool busy = emote_ != E_NONE || emoteWait_ != E_NONE;
  bool lifting = liftsLegs(emote_) || liftsLegs(emoteWait_);
  float vx = 0, vy = 0, wz = 0;
  if (!busy && !in_.show) { vx = in_.vx; vy = in_.vy; wz = in_.wz; }
  int g = gait_.stepping() ? gait_.active() : gait_.selected();
  gait_.command(vx * gait_.speedMax(g), vy * gait_.speedMax(g), wz * gait_.yawMax(g));
  // a leg goes up only from the standard height, where its pose was checked in the CAD
  gait_.setHeight(lifting ? HEIGHT_STAND : clampf(in_.height, HEIGHT_MIN, HEIGHT_MAX));
  gait_.update(dt);
  if (emoteWait_ != E_NONE && !gait_.stepping() &&
      (!liftsLegs(emoteWait_) || fabsf(gait_.height() - HEIGHT_STAND) < 0.5f)) {
    emote_ = emoteWait_;
    emoteWait_ = E_NONE;
    et_ = 0;
  }

  // the pose the operator and the mood ask for, reached smoothly
  Pose tp = pose0();
  if (in_.show && !busy) {
    tp.roll = 10 * clampf(in_.roll, -1, 1);
    tp.pitch = 10 * clampf(in_.pitch, -1, 1);
    tp.yaw = 14 * clampf(in_.yaw, -1, 1);
  }
  if (!gait_.moving() && !lifting) {
    Pose m = moodPose(mood_);
    tp.z += m.z; tp.roll += m.roll; tp.pitch += m.pitch; tp.yaw += m.yaw;
  }
  float ar = POSE_RATE * dt, as = SHIFT_RATE * dt;
  bool posing = fabsf(pose_.roll - tp.roll) + fabsf(pose_.pitch - tp.pitch) + fabsf(pose_.yaw - tp.yaw) > 0.05f ||
                fabsf(pose_.x - tp.x) + fabsf(pose_.y - tp.y) + fabsf(pose_.z - tp.z) > 0.05f;
  pose_.x = approach(pose_.x, tp.x, as);
  pose_.y = approach(pose_.y, tp.y, as);
  pose_.z = approach(pose_.z, tp.z, as);
  pose_.roll = approach(pose_.roll, tp.roll, ar);
  pose_.pitch = approach(pose_.pitch, tp.pitch, ar);
  pose_.yaw = approach(pose_.yaw, tp.yaw, ar);

  Pose ep = pose0();
  float lift[NLEG] = {0}, wq[NLEG] = {0};
  Angles eq[NLEG];
  for (int i = 0; i < NLEG; i++) eq[i] = q[i];
  if (emote_ != E_NONE) emoteUpdate(dt, ep, lift, wq, eq);
  Pose p = {pose_.x + ep.x, pose_.y + ep.y, pose_.z + ep.z, pose_.roll + ep.roll, pose_.pitch + ep.pitch,
            pose_.yaw + ep.yaw};
  p.roll = clampf(p.roll, -12, 12);
  p.pitch = clampf(p.pitch, -12, 12);
  p.yaw = clampf(p.yaw, -16, 16);
  p.x = clampf(p.x, -45, 45);
  p.y = clampf(p.y, -45, 45);
  float h = gait_.height();
  p = scaled(p, 1, h);   // keeps the battery off the floor: its lowest corner sits h + z - 64 - tilt above it

  V3 feet[NLEG];
  for (int i = 0; i < NLEG; i++) {
    feet[i] = gait_.foot[i];
    feet[i].z += lift[i];   // an emote's foot lift
  }
  // a pose the legs can't reach (tilting hard at full height, say) is scaled back until they can
  if (!fits(feet, p)) {
    float lo = 0, hi = 1;
    for (int k = 0; k < 7; k++) {
      float mid = 0.5f * (lo + hi);
      if (fits(feet, scaled(p, mid, h))) lo = mid;
      else hi = mid;
    }
    p = scaled(p, lo, h);
  }
  legsFromFeet(feet, p);
  for (int i = 0; i < NLEG; i++)
    if (wq[i] > 0) {
      for (int j = 0; j < NJOINT; j++) q[i][j] = lerpf(q[i][j], eq[i][j], wq[i]);
      clampJoints(q[i]);
    }
  enforceNeighbours(q);

  // idle: the coxa servos let go (they hunt in their backlash); after IDLE_SIT_S, sit down
  bool sticks = fabsf(in_.vx) + fabsf(in_.vy) + fabsf(in_.wz) > 0.05f ||
                (in_.show && fabsf(in_.roll) + fabsf(in_.pitch) + fabsf(in_.yaw) > 0.05f);
  bool active = gait_.moving() || busy || posing || sticks;
  still_ = active ? 0 : still_ + dt;
  idle_ = (sticks || busy || gait_.moving()) ? 0 : idle_ + dt;
  for (int i = 0; i < NLEG; i++) on[i] = still_ > 1.0f ? (ALL & ~1) : ALL;
  if (IDLE_SIT_S > 0 && idle_ > IDLE_SIT_S) {
    autoSat_ = true;
    sit();
  }
}

void Motion::update(float dt) {
  if (dt <= 0) return;
  t_ += dt;
  // with no temperature sensors, a time budget stands in for them
  bool loaded = mode_ == M_WAKE || mode_ == M_RISE || mode_ == M_STAND || mode_ == M_LOWER;
  if (!sensors_) {
    budget_ = loaded ? budget_ + dt : fmaxf(0, budget_ - BUDGET_LEAK * dt);
    if (budget_ >= BUDGET_S && !(locks_ & LOCK_BUDGET)) lock(LOCK_BUDGET, true);
    else if ((locks_ & LOCK_BUDGET) && budget_ <= 0.4f * BUDGET_S) lock(LOCK_BUDGET, false);
  } else {
    budget_ = 0;
    locks_ &= ~LOCK_BUDGET;
  }

  V3 feet[NLEG];
  switch (mode_) {
    case M_OFF:
      for (int i = 0; i < NLEG; i++) on[i] = 0;
      break;
    case M_WAKE: {   // the rest pose (on the battery), one servo after another
      for (int i = 0; i < NLEG; i++) feet[i] = homeFoot(i, HEIGHT_REST, REACH);
      legsFromFeet(feet, pose0());
      int n = (int)(t_ / T_WAKE_STEP);
      for (int k = 0; k < NLEG; k++) {
        int leg = WAKE_ORDER[k];
        on[leg] = 0;
        for (int j = 0; j < NJOINT; j++)
          if (k * NJOINT + j < n) on[leg] |= 1 << j;
      }
      h_ = HEIGHT_REST;
      for (int i = 0; i < NLEG; i++) out_[i] = q[i];   // a servo that comes on goes straight to its pose
      if (t_ > (int)NLEG * (int)NJOINT * T_WAKE_STEP + T_SETTLE) {
        h0_ = HEIGHT_REST;
        h1_ = clampf(in_.height, HEIGHT_MIN, HEIGHT_MAX);
        gait_.reset(h0_);
        setMode(M_RISE);
      }
      return;
    }
    case M_RISE:
      h_ = lerpf(h0_, h1_, smooth01(t_ / T_RISE));
      for (int i = 0; i < NLEG; i++) {
        feet[i] = homeFoot(i, h_, REACH);
        on[i] = ALL;
      }
      legsFromFeet(feet, pose0());
      if (t_ >= T_RISE) {
        gait_.reset(h1_);
        pose_ = pose0();
        idle_ = still_ = 0;
        emote_ = emoteWait_ = E_NONE;
        setMode(M_STAND);
      }
      break;
    case M_STAND:
      standUpdate(dt);
      break;
    case M_LOWER: {
      for (int i = 0; i < NLEG; i++) on[i] = ALL;
      if (gait_.stepping()) {   // finish the steps first: every foot comes home
        gait_.command(0, 0, 0);
        gait_.update(dt);
        legsFromFeet(gait_.foot, pose_);
        h0_ = h_ = gait_.height();
        t_ = 0;
        break;
      }
      if (t_ <= dt * 1.01f) lowerFrom_ = pose_;   // the first lowering tick
      float s = smooth01(t_ / T_LOWER), k = 1 - s;
      h_ = lerpf(h0_, HEIGHT_REST, s);
      Pose p = {lowerFrom_.x * k, lowerFrom_.y * k, lowerFrom_.z * k, lowerFrom_.roll * k,
                lowerFrom_.pitch * k, lowerFrom_.yaw * k};
      for (int i = 0; i < NLEG; i++) {
        feet[i] = gait_.foot[i];
        feet[i].z = -(FEMUR_DROP + h_);
      }
      legsFromFeet(feet, p);
      if (t_ >= T_LOWER) {
        pose_ = pose0();
        setMode(M_REST);
      }
      break;
    }
    case M_REST:
      if (t_ >= T_REST) relax();
      break;
    case M_MANUAL:
      for (int i = 0; i < NLEG; i++) {
        for (int j = 0; j < NJOINT; j++) {
          if (on[i] & (1 << j)) q[i][j] = approach(q[i][j], target_[i][j], MANUAL_SPEED * dt);
          else q[i][j] = target_[i][j];
        }
        clampJoints(q[i]);
      }
      break;
  }
  slew(dt, SLEW);
}
