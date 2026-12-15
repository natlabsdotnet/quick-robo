// Host stand-in (test/firmware_sim.cpp)
#pragma once
#include <Arduino.h>
class IPAddress { public: String toString() const { return String(); } };
enum { WIFI_STA = 1, WIFI_AP = 2 };
enum { WL_CONNECTED = 3 };
class WiFiClass {
 public:
  bool mode(int);
  bool setAutoReconnect(bool);
  int begin(const char *, const char *);
  bool softAP(const char *, const char *);
  bool setSleep(bool);
  int status();
  IPAddress localIP();
  IPAddress softAPIP();
  uint8_t softAPgetStationNum();
};
extern WiFiClass WiFi;
