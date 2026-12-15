// The FlySky FS-R6B receiver: six servo-pulse lines read with pin interrupts (ESP32, Arduino core).
// Channels count from 0 here: RC_X (CH1) ... RC_KNOB (CH6).
#pragma once
#include <Arduino.h>

enum RcChannel { RC_X, RC_Y, RC_THROTTLE, RC_TURN, RC_STAND, RC_KNOB, NRC };

class Rc {
 public:
  void begin();
  void update();                       // once a frame: filtered widths and the link state
  bool link() const { return link_; }  // the four sticks all seen in the last RC_LOST_MS
  bool everSeen() const { return seen_; }
  int width(int ch) const { return w_[ch]; }        // us, median of the last three; 0 = none lately
  int frameUs(int ch) const { return per_[ch]; }    // us from one pulse's start to the next; 0 = unknown
  float stick(int ch) const;           // -1..1 about the stored centre, with the dead band and reversing
  float lever(int ch) const;           // 0..1 over 1000-2000 us (the throttle), reversing applied
  void centre();                       // sticks centred now: store CH1, CH2 and CH4's centres
  void reverse(int ch);                // flip a channel, saved
  bool reversed(int ch) const { return rev_ & (1 << ch); }
  int16_t centreOf(int ch) const { return c_[ch]; }

 private:
  int w_[NRC] = {0}, per_[NRC] = {0};
  uint32_t lastMs_[NRC] = {0};
  int16_t c_[NRC] = {1500, 1500, 1500, 1500, 1500, 1500};
  uint8_t rev_ = 0;
  bool link_ = false, seen_ = false;
};
