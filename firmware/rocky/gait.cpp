#include "gait.h"

#include "config.h"

// Offsets as in the simulation (sim/gaits.py). Ripple: each side steps front, middle, rear, the sides half a
// cycle apart, two feet up at a time. Wave: one foot at a time. Tripod: LF, RM, LR against RF, LM, RR.
const GaitSpec GAITS[NGAIT] = {
  {"wave", 5.0f / 6, HZ_WAVE, {2.0f / 6, 1.0f / 6, 0.0f, 5.0f / 6, 4.0f / 6, 3.0f / 6}},
  {"ripple", 2.0f / 3, HZ_RIPPLE, {2.0f / 3, 1.0f / 3, 0.0f, 1.0f / 6, 5.0f / 6, 0.5f}},
  {"tripod", 0.5f, HZ_TRIPOD, {0.0f, 0.5f, 0.0f, 0.5f, 0.0f, 0.5f}},
  {"fast", 0.5f, HZ_TRIPOD_FAST, {0.0f, 0.5f, 0.0f, 0.5f, 0.0f, 0.5f}},
};

static float frac(float x) { return x - floorf(x); }

static float approach(float v, float target, float step) {
  if (v < target) return fminf(v + step, target);
  return fmaxf(v - step, target);
}

V3 Gait::home(int leg) const { return homeFoot(leg, h_, REACH); }

void Gait::reset(float height) {
  h_ = th_ = height;
  stepping_ = stopping_ = false;
  idle_ = 0;
  vx_ = vy_ = wz_ = tvx_ = tvy_ = twz_ = 0;
  act_ = sel_;
  for (int i = 0; i < NLEG; i++) {
    foot[i] = home(i);
    swing[i] = false;
    settled_[i] = false;
    lift_[i] = foot[i];
    swStart_[i] = 0;
  }
}

void Gait::select(int g) {
  if (g < 0 || g >= NGAIT) return;
  sel_ = g;
  if (!stepping_) act_ = g;
}

void Gait::command(float vx, float vy, float wz) { tvx_ = vx; tvy_ = vy; twz_ = wz; }

void Gait::setHeight(float h) { th_ = clampf(h, HEIGHT_REST, HEIGHT_MAX); }

float Gait::speedMax(int g) const { return STRIDE_MAX * GAITS[g].hz / GAITS[g].duty; }

float Gait::yawMax(int g) const {
  float r = 0;   // the farthest rest spot from the body centre
  for (int i = 0; i < NLEG; i++) r = fmaxf(r, len2(homeFoot(i, h_, REACH)));
  return degf(speedMax(g) / r);
}

// Scales a command down until no foot's stride passes STRIDE_MAX.
void Gait::limit(float &vx, float &vy, float &wz, int g) const {
  float ts = GAITS[g].duty / GAITS[g].hz, w = radf(wz), worst = 0;
  for (int i = 0; i < NLEG; i++) {
    V3 p = homeFoot(i, h_, REACH);
    float sx = (vx - w * p.y) * ts, sy = (vy + w * p.x) * ts;
    worst = fmaxf(worst, sqrtf(sx * sx + sy * sy));
  }
  if (worst > STRIDE_MAX) {
    float k = STRIDE_MAX / worst;
    vx *= k; vy *= k; wz *= k;
  }
}

void Gait::update(float dt) {
  if (dt <= 0) return;
  // the target, within the stride of the gait that will run
  int g = stepping_ ? act_ : sel_;
  float tvx = tvx_, tvy = tvy_, twz = twz_;
  limit(tvx, tvy, twz, g);
  bool want = fabsf(tvx) + fabsf(tvy) > 1.0f || fabsf(twz) > 0.5f;

  if (!stepping_ && want) {          // start
    act_ = sel_;
    g = act_;
    stepping_ = true;
    stopping_ = false;
    idle_ = 0;
  }
  const GaitSpec &G = GAITS[g];
  float ts = G.duty / G.hz;
  // speeds change by at most a full-speed step per stance, so a stance foot never passes its stride
  float acc = speedMax(g) / ts, yacc = yawMax(g) / ts;
  if (!stepping_) { tvx = tvy = twz = 0; }
  vx_ = approach(vx_, tvx, acc * dt);
  vy_ = approach(vy_, tvy, acc * dt);
  wz_ = approach(wz_, twz, yacc * dt);
  h_ = approach(h_, th_, HEIGHT_RATE * dt);
  float ground = -(FEMUR_DROP + h_);

  if (!stepping_) {
    for (int i = 0; i < NLEG; i++) foot[i].z = ground;
    return;
  }
  // stopping: once the speeds reach zero, a foot already home stays down; the others step home in their turn.
  // A full cycle after the slow-down every foot has stepped, so no new swings start after that either way.
  bool still = !want && vx_ == 0 && vy_ == 0 && wz_ == 0;
  if (want) { idle_ = 0; stopping_ = false; }
  else if ((idle_ += dt) > ts + 1.0f / G.hz) stopping_ = true;

  phase_ = frac(phase_ + G.hz * dt);
  float w = radf(wz_);
  // aim each footfall at the speed expected a quarter of a stance after landing, so a foot that lands while
  // the robot speeds up still passes its rest spot near mid-stance
  float q4 = 0.25f * ts;
  float ax = approach(vx_, tvx, acc * q4), ay = approach(vy_, tvy, acc * q4);
  float aw = radf(approach(wz_, twz, yacc * q4));
  // lower bodies lift their feet less: the shin would fold past its limit
  float stepH = clampf(h_ - 58.0f, 15.0f, STEP_HEIGHT);
  for (int i = 0; i < NLEG; i++) {
    float lp = frac(phase_ + G.offset[i]);
    V3 hm = home(i);
    if (swing[i] && lp < G.duty) swing[i] = false;          // landed
    if (want) settled_[i] = false;
    else if (still && !swing[i] && len2(v3(foot[i].x - hm.x, foot[i].y - hm.y, 0)) < SETTLE_MM) settled_[i] = true;
    if (!swing[i] && lp >= G.duty && !stopping_ && !settled_[i]) {
      // lift off, unless too little of this swing is left (a late start): then wait for the next
      if ((1.0f - lp) >= 0.5f * (1.0f - G.duty)) {
        swing[i] = true;
        lift_[i] = foot[i];
        swStart_[i] = lp;
      }
    }
    if (swing[i]) {
      float s = clampf((lp - swStart_[i]) / (1.0f - swStart_[i]), 0, 1);
      // land where the foot will pass under its rest spot at mid-stance
      float tx = hm.x + (ax - aw * hm.y) * ts * 0.5f, ty = hm.y + (ay + aw * hm.x) * ts * 0.5f;
      float c = s - sinf(2 * (float)M_PI * s) / (2 * (float)M_PI);
      foot[i].x = lift_[i].x + (tx - lift_[i].x) * c;
      foot[i].y = lift_[i].y + (ty - lift_[i].y) * c;
      float room = liftRoom(i, foot[i].x, foot[i].y, ground);   // a foot swung inward has less
      foot[i].z = ground + fminf(stepH, room) * 0.5f * (1 - cosf(2 * (float)M_PI * s));
    } else {
      // on the ground: the floor moves past the body
      float x = foot[i].x, y = foot[i].y;
      foot[i].x += (-vx_ + w * y) * dt;
      foot[i].y += (-vy_ - w * x) * dt;
      foot[i].z = ground;
      // a planted foot never wanders far past its stride (only a command change mid-stance could push it)
      float dx = foot[i].x - hm.x, dy = foot[i].y - hm.y, d = sqrtf(dx * dx + dy * dy);
      const float rmax = STRIDE_MAX * 0.5f + 12.0f;
      if (d > rmax) { foot[i].x = hm.x + dx * rmax / d; foot[i].y = hm.y + dy * rmax / d; }
    }
  }
  if (!want) {
    bool busy = false;   // a foot in the air, or (before the backstop) one not yet home
    for (int i = 0; i < NLEG; i++) busy |= swing[i] || (!stopping_ && !settled_[i]);
    if (!busy) {
      stepping_ = false;
      stopping_ = false;
      vx_ = vy_ = wz_ = 0;
      act_ = sel_;
    }
  }
}
