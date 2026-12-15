// Joint angle <-> servo pulse, per servo (pure C++).
//
// Two numbers come from the bench, before assembly: the pulses that turn the horn 45 deg clockwise and
// 45 deg counter-clockwise from 1500 us, seen looking at the horn. They give each servo's direction and its
// scale on each side. One comes from the assembled robot: the trim, a few degrees that make up for the
// printed horn's 7.2 deg spline steps. The horns go on with the servo at 1500 us and the joint at its
// standing angle (FIT_ANGLE).
#pragma once
#include <stdint.h>

struct ServoCal {
  int16_t cw;      // us at 45 deg clockwise (default 1000: MG996R pulses grow counter-clockwise)
  int16_t ccw;     // us at 45 deg counter-clockwise (default 2000)
  float trim;      // deg, joint convention: + moves the joint its + way
  uint8_t flags;   // CAL_BENCH: cw/ccw measured; CAL_TRIM: trim set on the robot
};
enum { CAL_BENCH = 1, CAL_TRIM = 2 };

ServoCal calDefault();
bool calSane(const ServoCal &c);                          // a measured pair that makes sense
float calPulse(const ServoCal &c, int joint, float deg);  // joint angle -> us (not yet clamped)
float calAngle(const ServoCal &c, int joint, float us);   // us -> joint angle (for showing)
float calServoPulse(const ServoCal &c, float cwDeg);      // horn turned cwDeg clockwise from 1500 -> us
