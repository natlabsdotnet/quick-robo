// Servo temperatures (DS18B20s on one 1-Wire line) and the battery voltage (ESP32, Arduino core).
// A small task on core 0 does the slow work: a temperature conversion every second, the battery every 50 ms.
#pragma once
#include <Arduino.h>

class Sensors {
 public:
  static const int MAX = 8;
  void begin();                     // finds the sensors, starts the task
  int count() const;                // sensors found
  float temp(int i) const;          // deg C; NAN if that one hasn't read in the last 5 s
  float hottest() const;            // NAN if none is reading
  bool tempsOk() const { return !isnan(hottest()); }
  void romId(int i, char *out) const;   // 16 hex digits
  void rescan();                    // look for sensors again (after plugging one in)

  float vbat() const;               // volts, averaged over about 2 s
  bool battery() const { return vbat() > 6.0f; }   // below that: no pack, the ESP32 runs on USB
  float vbatRatio() const;
  void setVbatRatio(float r);       // saved
};
