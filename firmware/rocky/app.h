// What the parts of the robot's firmware share (ESP32, Arduino core).
#pragma once
#include <Arduino.h>

#include "config.h"
#include "motion.h"
#include "net.h"
#include "rc.h"
#include "sensors.h"
#include "servos.h"

// What the console (serial, or the laptop over Wi-Fi) asks for; added to the receiver's sticks each frame.
struct ConsoleIn {
  float vx = 0, vy = 0, wz = 0;      // -1..1, until `until`
  uint32_t until = 0;                // millis()
  bool show = false;
  float roll = 0, pitch = 0, yaw = 0;
  float height = HEIGHT_STAND;
  bool heightSet = false;            // set from the console: the throttle takes over again once it moves
  int heightThrottle = 0;            // the throttle's width when it was set
};

extern Motion motion;
extern Servos servos;
extern Rc rc;
extern Sensors sensors;
extern Net net;
extern ConsoleIn con;
extern bool rcArmed;                 // the stand/sit channel was seen at "sit" since the link came up
extern bool rcShow;                  // the CH6 knob is in its show-mode zone

bool requestStand(Print *out);       // checks the battery and the bench state, then stands
void stopAll();                      // every servo off now, bench pulses too

// console.cpp
void consolePoll();                  // serial and Wi-Fi lines
void consoleTick(uint32_t ms);       // once a frame: servos brought up one at a time, walk timeouts
void command(char *line, Print &out);
void status(Print &out);
