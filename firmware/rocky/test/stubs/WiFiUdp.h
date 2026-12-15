// Host stand-in (test/firmware_sim.cpp)
#pragma once
#include <WiFi.h>
class WiFiUDP {
 public:
  uint8_t begin(uint16_t);
  int parsePacket();
  IPAddress remoteIP();
  uint16_t remotePort();
  int read(char *, size_t);
  int beginPacket(IPAddress, uint16_t);
  size_t write(const uint8_t *, size_t);
  int endPacket();
};
