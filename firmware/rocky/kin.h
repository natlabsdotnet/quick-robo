// Leg kinematics and joint limits, matching the hexapod CAD (pure C++: also builds on a PC for the tests).
#pragma once
#include <math.h>
#include <stdint.h>

enum Leg { LF, LM, LR, RF, RM, RR, NLEG };
enum Joint { COXA, FEMUR, TIBIA, NJOINT };
extern const char *const LEG_NAME[NLEG];
extern const char *const JOINT_NAME[NJOINT];

struct V3 {
  float x, y, z;
};
inline V3 v3(float x, float y, float z) { return V3{x, y, z}; }
inline V3 operator+(V3 a, V3 b) { return V3{a.x + b.x, a.y + b.y, a.z + b.z}; }
inline V3 operator-(V3 a, V3 b) { return V3{a.x - b.x, a.y - b.y, a.z - b.z}; }
inline V3 operator*(V3 a, float k) { return V3{a.x * k, a.y * k, a.z * k}; }
inline float len2(V3 a) { return sqrtf(a.x * a.x + a.y * a.y); }   // length in plan (x, y)

inline float radf(float d) { return d * 0.017453293f; }
inline float degf(float r) { return r * 57.29578f; }
inline float clampf(float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }
inline float lerpf(float a, float b, float t) { return a + (b - a) * t; }
inline float smooth01(float t) {   // smoothstep: 0 -> 1 with zero speed at both ends
  t = clampf(t, 0.0f, 1.0f);
  return t * t * (3.0f - 2.0f * t);
}

struct Angles {   // one leg, degrees, CAD convention
  float a[NJOINT];
  float &operator[](int j) { return a[j]; }
  float operator[](int j) const { return a[j]; }
};

// Body pose relative to the walking frame: a shift (mm) and roll, pitch, yaw (deg) about the body centre.
// + roll lifts the left side, + pitch dips the nose, + yaw turns left.
struct Pose {
  float x, y, z, roll, pitch, yaw;
};
inline Pose pose0() { return Pose{0, 0, 0, 0, 0, 0}; }

V3 homeFoot(int leg, float height, float reach);       // a foot at rest, body frame
bool ik(int leg, V3 foot, Angles &out);                // body frame -> joints; false if it had to clamp
V3 fk(int leg, const Angles &q);                       // joints -> foot, body frame
V3 toBody(const Pose &p, V3 foot);                     // walking frame -> body frame, for a posed body
V3 toWalk(const Pose &p, V3 foot);                     // and back

float liftRoom(int leg, float x, float y, float groundZ); // how high a foot here can rise before the shin folds too far
float femurCap(float coxa);                             // the highest femur angle at this coxa angle
float tibiaFloor(float femur);                          // the most folded tibia angle at this femur angle
bool jointOk(const Angles &q);
int clampJoints(Angles &q);                             // into the ranges; returns how many joints moved
int neighbourClosing(const Angles q[NLEG], float worst[1]);
int enforceNeighbours(Angles q[NLEG]);                  // opens any side pair that closes past NEIGHBOUR_MAX
// The four side pairs (A, B), B mounted 45 deg counter-clockwise of A: they close when A's coxa minus B's grows.
extern const uint8_t PAIRS[4][2];
