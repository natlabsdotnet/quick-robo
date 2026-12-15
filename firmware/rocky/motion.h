// What the robot is doing: sitting, standing up, walking, showing off, sitting down (pure C++).
// It turns the operator's wishes into 18 joint angles and says which servos get pulses.
#pragma once
#include "gait.h"
#include "kin.h"

enum Mode { M_OFF, M_WAKE, M_RISE, M_STAND, M_LOWER, M_REST, M_MANUAL };
enum Emote { E_NONE, E_WAVE_L, E_WAVE_R, E_HELLO, E_BOUNCE, E_LOOK, E_WIGGLE, NEMOTE };
enum Mood { MOOD_NEUTRAL, MOOD_HAPPY, MOOD_CURIOUS, MOOD_SAD, MOOD_ANGRY, NMOOD };
enum Lock { LOCK_HEAT = 1, LOCK_BATT = 2, LOCK_BUDGET = 4, LOCK_RC = 8, LOCK_FAULT = 16 };
extern const char *const MODE_NAME[];
extern const char *const EMOTE_NAME[NEMOTE];
extern const char *const MOOD_NAME[NMOOD];

struct Inputs {
  float vx, vy, wz;          // walking, -1..1 of the gait's top speed
  float roll, pitch, yaw;    // show mode, -1..1
  float height;              // mm, femur axis above the ground
  bool show;                 // sticks pose the body instead of walking
};

class Motion {
 public:
  void begin();
  bool stand();                       // false (and why()) if a lock forbids it
  void sit();
  void relax();                       // every servo off now
  bool emote(int e);                  // while standing; waits for the feet to stop
  void mood(int m);
  void gait(int g) { gait_.select(g); }
  void inputs(const Inputs &in) { in_ = in; }
  void lock(uint8_t bits, bool on);
  void hasTempSensors(bool yes) { sensors_ = yes; }
  void update(float dt);

  // manual control (console): joints move to their targets at a gentle speed
  void manual();                      // hold where the joints are (or the rest pose from off)
  void manualJoint(int leg, int j, float deg);
  void manualLeg(int leg, const Angles &q);
  void manualFoot(int leg, V3 bodyFoot);
  void manualPose(const Angles &q);   // every leg
  void manualEnable(int leg, uint8_t mask) { on[leg] = mask; }

  Mode mode() const { return mode_; }
  uint8_t locks() const { return locks_; }
  const char *why() const { return why_; }
  int emoteRunning() const { return emote_; }
  int moodNow() const { return mood_; }
  bool autoSat() const { return autoSat_; }
  bool walking() const { return gait_.moving(); }
  float budget() const { return budget_; }
  float height() const { return mode_ == M_STAND ? gait_.height() : h_; }
  const Gait &gaitState() const { return gait_; }
  Pose pose() const { return pose_; }
  int clampCount() const { return clamps_; }

  Angles q[NLEG];     // joint targets (deg)
  uint8_t on[NLEG];   // bit j set: that joint's servo gets pulses

 private:
  void setMode(Mode m);
  void legsFromFeet(const V3 feetWalk[NLEG], const Pose &p);
  void standUpdate(float dt);
  void emoteUpdate(float dt, Pose &ep, float lift[NLEG], float wq[NLEG], Angles eq[NLEG]);
  void slew(float dt, float degPerS);
  bool fits(const V3 feet[NLEG], const Pose &p) const;
  Pose scaled(const Pose &p, float k, float height) const;

  Mode mode_ = M_OFF;
  Gait gait_;
  Inputs in_ = {0, 0, 0, 0, 0, 0, 100, false};
  float t_ = 0;                       // time in the current mode
  float h_ = 56, h0_ = 56, h1_ = 100;
  Pose pose_ = {0, 0, 0, 0, 0, 0};    // the body's actual pose (smoothed)
  int emote_ = E_NONE, emoteWait_ = E_NONE, mood_ = MOOD_NEUTRAL;
  float et_ = 0;
  Pose lowerFrom_ = {0, 0, 0, 0, 0, 0};   // the pose the body leaves when it starts lowering
  uint8_t locks_ = 0;
  bool sensors_ = false, autoSat_ = false;
  float idle_ = 0, still_ = 0, budget_ = 0;
  int clamps_ = 0;
  Angles target_[NLEG];               // manual targets
  Angles out_[NLEG];                  // last output, for the slew limit
  const char *why_ = "";
};
