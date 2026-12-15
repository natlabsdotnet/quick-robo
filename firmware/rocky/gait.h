// Walking: wave, ripple and tripod gaits, open loop, as in the simulation (pure C++).
// Stance feet move at constant speed under the body (the reference robot's creator found that anything else
// made the feet slip); swing feet follow a cycloid, lifting STEP_HEIGHT. Each foot lands where it will pass
// under its rest spot at mid-stance, so the command can change at any time and the feet stay centred.
#pragma once
#include "kin.h"

enum GaitId { G_WAVE, G_RIPPLE, G_TRIPOD, G_TRIPOD_FAST, NGAIT };

struct GaitSpec {
  const char *name;
  float duty;           // share of a cycle each foot spends on the ground
  float hz;             // cycles per second
  float offset[NLEG];   // phase offsets; a foot is down while (phase + offset) mod 1 < duty
};
extern const GaitSpec GAITS[NGAIT];

class Gait {
 public:
  void reset(float height);                       // feet at rest on the ground, not stepping
  void select(int g);                             // used from the next start
  void command(float vx, float vy, float wz);     // target: mm/s forward, mm/s left, deg/s left (walking frame)
  void setHeight(float h);                        // target, reached at HEIGHT_RATE
  void update(float dt);

  bool stepping() const { return stepping_; }
  bool moving() const { return stepping_ || fabsf(vx_) + fabsf(vy_) > 0.5f || fabsf(wz_) > 0.2f; }
  int active() const { return act_; }
  int selected() const { return sel_; }
  float height() const { return h_; }
  float speedMax(int g) const;                    // mm/s, a full stride straight ahead
  float yawMax(int g) const;                      // deg/s, a full stride turning on the spot
  void current(float &vx, float &vy, float &wz) const { vx = vx_; vy = vy_; wz = wz_; }
  float cycle() const { return phase_; }

  V3 foot[NLEG];       // walking frame
  bool swing[NLEG];

 private:
  void limit(float &vx, float &vy, float &wz, int g) const;
  V3 home(int leg) const;
  int sel_ = G_RIPPLE, act_ = G_RIPPLE;
  float phase_ = 0;
  bool stepping_ = false, stopping_ = false;
  float idle_ = 0;
  float vx_ = 0, vy_ = 0, wz_ = 0, tvx_ = 0, tvy_ = 0, twz_ = 0;
  float h_ = 100, th_ = 100;
  V3 lift_[NLEG];
  float swStart_[NLEG];
  bool settled_[NLEG] = {};    // stopping: this foot is home and stays down
  static constexpr float SETTLE_MM = 2.0f;
};
