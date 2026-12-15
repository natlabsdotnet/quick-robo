#include "calib.h"

#include <math.h>

#include "config.h"

ServoCal calDefault() { return ServoCal{1000, 2000, 0.0f, 0}; }

bool calSane(const ServoCal &c) {
  // Each side 250-900 us for 45 deg (5.5-20 us/deg), on opposite sides of 1500.
  float a = c.cw - 1500.0f, b = c.ccw - 1500.0f;
  return a * b < 0 && fabsf(a) >= 250 && fabsf(a) <= 900 && fabsf(b) >= 250 && fabsf(b) <= 900;
}

float calServoPulse(const ServoCal &c, float cw) {
  if (cw >= 0) return 1500.0f + cw / 45.0f * (c.cw - 1500.0f);
  return 1500.0f + (-cw) / 45.0f * (c.ccw - 1500.0f);
}

float calPulse(const ServoCal &c, int joint, float deg) {
  float d = deg - FIT_ANGLE[joint] + c.trim;   // joint turn from where the horn went on
  return calServoPulse(c, JOINT_DIR[joint] * d);
}

float calAngle(const ServoCal &c, int joint, float us) {
  float u = us - 1500.0f, cw;
  if (u == 0) cw = 0;
  else if ((u > 0) == (c.cw > 1500)) cw = u / (c.cw - 1500.0f) * 45.0f;   // on the clockwise side
  else cw = -u / (c.ccw - 1500.0f) * 45.0f;
  return JOINT_DIR[joint] * cw + FIT_ANGLE[joint] - c.trim;
}
