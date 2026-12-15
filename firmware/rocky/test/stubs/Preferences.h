// Host stand-in (test/firmware_sim.cpp)
#pragma once
#include <Arduino.h>
class Preferences {
 public:
  bool begin(const char *, bool);
  void end();
  uint32_t getUInt(const char *, uint32_t);
  size_t putUInt(const char *, uint32_t);
  uint8_t getUChar(const char *, uint8_t);
  size_t putUChar(const char *, uint8_t);
  float getFloat(const char *, float);
  size_t putFloat(const char *, float);
  size_t getBytesLength(const char *);
  size_t getBytes(const char *, void *, size_t);
  size_t putBytes(const char *, const void *, size_t);
};
