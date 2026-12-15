// Host stand-in (test/firmware_sim.cpp)
#pragma once
#include <Arduino.h>
class TwoWire {
 public:
  bool begin(int, int, uint32_t);
  void setTimeOut(uint16_t);
  void beginTransmission(uint16_t);
  size_t write(uint8_t);
  size_t write(const uint8_t *, size_t);
  uint8_t endTransmission(bool stop = true);
  uint8_t requestFrom(int, int);
  int read();
};
extern TwoWire Wire;
