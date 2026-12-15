// Wi-Fi and the UDP console: the laptop (Rocky's voice) sends the same commands as the serial console,
// one per line, and gets the replies back. Its own access point by default, or a network (a phone hotspot).
#pragma once
#include <Arduino.h>

class Net {
 public:
  void begin();
  bool poll(char *line, size_t max);       // the next line from the laptop, if any
  void reply(const char *s, size_t n);     // back to whoever sent it
  void info(Print &out);
};
