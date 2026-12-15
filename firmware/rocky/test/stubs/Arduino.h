// Host stand-ins for the parts of the ESP32 Arduino API the firmware uses (test/firmware_sim.cpp implements
// them): enough to run the whole firmware on a PC against simulated servo boards and a simulated receiver.
#pragma once
#include <math.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <ctype.h>
#define ESP_ARDUINO_VERSION_MAJOR 3
#define ARDUINO_ISR_ATTR
#define INPUT 0x01
#define OUTPUT 0x03
#define INPUT_PULLUP 0x05
#define INPUT_PULLDOWN 0x09
#define OUTPUT_OPEN_DRAIN 0x13
#define HIGH 1
#define LOW 0
#define CHANGE 3
#define constrain(amt, low, high) ((amt) < (low) ? (low) : ((amt) > (high) ? (high) : (amt)))
class String { public: const char *c_str() const { return ""; } };
class Print {
 public:
  virtual ~Print() {}
  virtual size_t write(uint8_t) = 0;
  virtual size_t write(const uint8_t *b, size_t n) { for (size_t i = 0; i < n; i++) write(b[i]); return n; }
  size_t printf(const char *f, ...) __attribute__((format(printf, 2, 3)));
  size_t print(const char *s) { return write((const uint8_t *)s, strlen(s)); }
  size_t println(const char *s) { return print(s) + print("\n"); }
  size_t println() { return print("\n"); }
};
class Stream : public Print {
 public:
  virtual int available() = 0;
  virtual int read() = 0;
};
class HWCDC : public Stream {
 public:
  void begin(unsigned long) {}
  operator bool() const { return true; }
  size_t write(uint8_t c) override;
  int available() override;
  int read() override;
};
extern HWCDC Serial;
unsigned long millis();
unsigned long micros();
void delay(uint32_t);
void delayMicroseconds(uint32_t);
void pinMode(uint8_t, uint8_t);
int digitalRead(uint8_t);
void digitalWrite(uint8_t, uint8_t);
#define digitalPinToInterrupt(p) (p)
void attachInterruptArg(uint8_t, void (*)(void *), void *, int);
unsigned long pulseIn(uint8_t, uint8_t, unsigned long);
uint32_t analogReadMilliVolts(uint8_t);
void rgbLedWrite(uint8_t, uint8_t, uint8_t, uint8_t);
typedef struct { int x; } portMUX_TYPE;
#define portMUX_INITIALIZER_UNLOCKED {0}
#define portENTER_CRITICAL(m) (void)(m)
#define portEXIT_CRITICAL(m) (void)(m)
#define portENTER_CRITICAL_ISR(m) (void)(m)
#define portEXIT_CRITICAL_ISR(m) (void)(m)
typedef uint32_t TickType_t;
TickType_t xTaskGetTickCount();
void vTaskDelayUntil(TickType_t *, TickType_t);
void vTaskDelay(TickType_t);
#define pdMS_TO_TICKS(ms) (ms)
int xTaskCreatePinnedToCore(void (*)(void *), const char *, uint32_t, void *, int, void *, int);
