// The two PCA9685 boards: joint angles in, servo pulses out (ESP32, Arduino core).
//
// A small driver of its own (no library): every output off before anything else, both clocks calibrated,
// each channel's pulse starting a little after the last, and each frame sent to a board in one I2C write.
// Per-servo calibration (calib.h) lives in flash; a raw pulse can override any servo for bench work.
#pragma once
#include <Arduino.h>

#include "calib.h"
#include "kin.h"

class Servos {
 public:
  bool begin();                                    // all outputs off first, then both boards set up
  void allOff();                                   // full off on every channel, now
  void write(const Angles q[NLEG], const uint8_t on[NLEG]);   // one frame; raw overrides win
  void check();                                    // about once a second: a board that reset is set up again
  bool ok(int b) const { return ok_[b]; }
  bool healthy() const { return ok_[0] && ok_[1]; }

  // frame rate and the boards' clocks
  float frameHz() const;                           // the real rate of board 0
  int hzSetting() const { return hz_; }
  bool setHz(int hz);                              // 40-100, saved
  uint32_t osc(int b) const { return osc_[b]; }
  bool oscSaved(int b) const { return oscSaved_[b]; }
  bool setOsc(int b, uint32_t hz);                 // saved, shared with the bench sketch
  bool calibrateClock(int b, Print &out);          // a jumper from that board's channel 15 PWM pin to PIN_CAL

  // calibration, per servo
  ServoCal cal[NLEG][NJOINT];
  void saveCal();
  void resetCal();

  // a raw pulse for one servo whatever the motion says (bench work); 0 clears it
  void raw(int leg, int j, float us);
  float rawUs(int leg, int j) const { return raw_[leg][j]; }
  void clearRaw();
  bool anyRaw() const;
  float sentUs(int leg, int j) const { return sent_[leg][j]; }   // last pulse sent, 0 = off

  static void scan(Print &out);

 private:
  bool setup(int b);
  bool writeReg(int b, uint8_t reg, uint8_t v);
  int readReg(int b, uint8_t reg);
  bool sendFrame(int b);
  void encode(int b, int ch, float us);
  uint8_t prescale(int b) const;

  bool ok_[2] = {false, false};
  uint8_t fails_[2] = {0, 0};
  uint32_t osc_[2] = {25000000, 25000000};
  bool oscSaved_[2] = {false, false};
  uint8_t ps_[2] = {121, 121};
  int hz_ = 50;
  uint8_t frame_[2][64];                           // LED0_ON_L .. LED15_OFF_H, as sent
  float raw_[NLEG][NJOINT];
  float sent_[NLEG][NJOINT];
  float calPin_[2] = {0, 0};                       // channel 15 during clock calibration
};
