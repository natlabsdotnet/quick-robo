#include "rc.h"

#include <Preferences.h>

#include "config.h"

// Written by the pin interrupt, read once a frame.
struct Edges {
  uint32_t rise;   // micros() at the last rising edge
  uint32_t at;     // micros() at the end of the last good pulse
  uint32_t per;    // rise to rise: the receiver's frame time
  uint16_t w[3];   // the last three good widths
  uint8_t k, cnt;
};
static volatile Edges E[NRC];
static portMUX_TYPE mux = portMUX_INITIALIZER_UNLOCKED;

static void ARDUINO_ISR_ATTR edge(void *arg) {
  int i = (int)(intptr_t)arg;
  uint32_t t = micros();
  bool high = digitalRead(PIN_RC[i]);
  portENTER_CRITICAL_ISR(&mux);
  if (high) {
    uint32_t p = t - E[i].rise;
    if (p >= 5000 && p <= 40000) E[i].per = p;
    E[i].rise = t;
  } else {
    uint32_t w = t - E[i].rise;
    if (w >= 800 && w <= 2200) {   // anything else is a missed edge or noise
      E[i].w[E[i].k] = (uint16_t)w;
      E[i].k = (E[i].k + 1) % 3;
      if (E[i].cnt < 3) E[i].cnt = E[i].cnt + 1;
      E[i].at = t;
    }
  }
  portEXIT_CRITICAL_ISR(&mux);
}

static int median3(int a, int b, int c) { return a > b ? (b > c ? b : (a > c ? c : a)) : (a > c ? a : (b > c ? c : b)); }

void Rc::begin() {
  Preferences p;
  p.begin("rocky", false);
  if (p.getBytesLength("rcc") == sizeof c_) p.getBytes("rcc", c_, sizeof c_);
  rev_ = p.getUChar("rcr", 0);
  p.end();
  for (int i = 0; i < NRC; i++)
    if (c_[i] < 1300 || c_[i] > 1700) c_[i] = 1500;
  for (int i = 0; i < NRC; i++) {
    pinMode(PIN_RC[i], INPUT_PULLDOWN);   // a channel with nothing plugged in stays quiet
    attachInterruptArg(digitalPinToInterrupt(PIN_RC[i]), edge, (void *)(intptr_t)i, CHANGE);
  }
}

void Rc::update() {
  uint32_t now = micros();
  int w[NRC][3], cnt[NRC];
  uint32_t at[NRC], per[NRC];
  portENTER_CRITICAL(&mux);
  for (int i = 0; i < NRC; i++) {
    for (int k = 0; k < 3; k++) w[i][k] = E[i].w[k];
    cnt[i] = E[i].cnt;
    at[i] = E[i].at;
    per[i] = E[i].per;
  }
  portEXIT_CRITICAL(&mux);
  bool all = true;
  for (int i = 0; i < NRC; i++) {
    bool fresh = cnt[i] > 0 && now - at[i] < RC_LOST_MS * 1000UL;
    if (!fresh) w_[i] = 0;
    else w_[i] = cnt[i] < 3 ? w[i][0] : median3(w[i][0], w[i][1], w[i][2]);
    per_[i] = fresh ? (int)per[i] : 0;
    if (i <= RC_TURN && !fresh) all = false;
  }
  link_ = all;
  if (link_) seen_ = true;
}

float Rc::stick(int ch) const {
  if (!w_[ch]) return 0;
  float d = w_[ch] - c_[ch];
  if (reversed(ch)) d = -d;
  float a = fabsf(d) - RC_DEADBAND;
  if (a <= 0) return 0;
  float s = fminf(a / (500.0f - RC_DEADBAND), 1.0f);
  return d < 0 ? -s : s;
}

float Rc::lever(int ch) const {
  if (!w_[ch]) return 0;
  float l = (w_[ch] - 1000) / 1000.0f;
  l = l < 0 ? 0 : l > 1 ? 1 : l;
  return reversed(ch) ? 1 - l : l;
}

void Rc::centre() {
  const int sticks[3] = {RC_X, RC_Y, RC_TURN};
  for (int ch : sticks)
    if (w_[ch] >= 1300 && w_[ch] <= 1700) c_[ch] = w_[ch];
  Preferences p;
  p.begin("rocky", false);
  p.putBytes("rcc", c_, sizeof c_);
  p.end();
}

void Rc::reverse(int ch) {
  if (ch < 0 || ch >= NRC) return;
  rev_ ^= 1 << ch;
  Preferences p;
  p.begin("rocky", false);
  p.putUChar("rcr", rev_);
  p.end();
}
