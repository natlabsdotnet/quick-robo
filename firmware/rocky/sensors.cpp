#include "sensors.h"

#include <Preferences.h>
#include <driver/gpio.h>

#include "config.h"

static uint8_t roms[Sensors::MAX][8];
static volatile int found = 0;
static volatile float temps[Sensors::MAX];
static volatile uint32_t readAt[Sensors::MAX];   // millis() of each sensor's last good reading, 0 = never
static volatile float vbatF = 0;
static volatile float ratio = VBAT_RATIO;
static volatile bool rescanAsked = true;

// ------------------------------------------------------------------ 1-Wire (Maxim application note 126 timing)
// The pin is an open-drain output with input on: writing 1 releases the line to the 4.7 kOhm pull-up.
static portMUX_TYPE owMux = portMUX_INITIALIZER_UNLOCKED;
static const gpio_num_t OW = (gpio_num_t)PIN_ONEWIRE;

static bool owReset() {
  if (!gpio_get_level(OW)) return false;   // held low: shorted, or no pull-up
  gpio_set_level(OW, 0);
  delayMicroseconds(480);
  portENTER_CRITICAL(&owMux);
  gpio_set_level(OW, 1);
  delayMicroseconds(70);
  bool presence = !gpio_get_level(OW);
  portEXIT_CRITICAL(&owMux);
  delayMicroseconds(410);
  return presence;
}

static void owWriteBit(int b) {
  portENTER_CRITICAL(&owMux);
  gpio_set_level(OW, 0);
  delayMicroseconds(b ? 6 : 60);
  gpio_set_level(OW, 1);
  delayMicroseconds(b ? 64 : 10);
  portEXIT_CRITICAL(&owMux);
}

static int owReadBit() {
  portENTER_CRITICAL(&owMux);
  gpio_set_level(OW, 0);
  delayMicroseconds(6);
  gpio_set_level(OW, 1);
  delayMicroseconds(9);
  int r = gpio_get_level(OW);
  portEXIT_CRITICAL(&owMux);
  delayMicroseconds(55);
  return r;
}

static void owWrite(uint8_t v) {
  for (int i = 0; i < 8; i++) owWriteBit((v >> i) & 1);
}

static uint8_t owRead() {
  uint8_t v = 0;
  for (int i = 0; i < 8; i++) v |= owReadBit() << i;
  return v;
}

static uint8_t crc8(const uint8_t *d, int n) {
  uint8_t c = 0;
  while (n--) {
    uint8_t b = *d++;
    for (int i = 0; i < 8; i++) {
      uint8_t mix = (c ^ b) & 1;
      c >>= 1;
      if (mix) c ^= 0x8C;
      b >>= 1;
    }
  }
  return c;
}

// Every DS18B20 on the line (Maxim application note 187's search).
static int search(uint8_t out[][8], int max) {
  uint8_t rom[8] = {0};
  int n = 0, lastDisc = 0;
  bool lastDevice = false;
  while (!lastDevice && n < max) {
    if (!owReset()) break;
    owWrite(0xF0);   // search ROM
    int lastZero = 0;
    bool ok = true;
    for (int bit = 1; bit <= 64; bit++) {
      int a = owReadBit(), b = owReadBit();
      if (a && b) { ok = false; break; }   // nobody answered
      int dir;
      if (a != b) dir = a;
      else {
        dir = bit < lastDisc ? (rom[(bit - 1) / 8] >> ((bit - 1) % 8)) & 1 : bit == lastDisc;
        if (!dir) lastZero = bit;
      }
      if (dir) rom[(bit - 1) / 8] |= 1 << ((bit - 1) % 8);
      else rom[(bit - 1) / 8] &= ~(1 << ((bit - 1) % 8));
      owWriteBit(dir);
    }
    if (!ok) break;
    lastDisc = lastZero;
    if (!lastDisc) lastDevice = true;
    if (crc8(rom, 7) == rom[7] && rom[0] == 0x28) memcpy(out[n++], rom, 8);   // 0x28: a DS18B20
  }
  return n;
}

static bool readTemp(const uint8_t *rom, float &t) {
  if (!owReset()) return false;
  owWrite(0x55);   // match ROM
  for (int i = 0; i < 8; i++) owWrite(rom[i]);
  owWrite(0xBE);   // read scratchpad
  uint8_t s[9];
  for (int i = 0; i < 9; i++) s[i] = owRead();
  // the CRC, and the config register's fixed bits (an all-zero read passes the CRC)
  if (crc8(s, 8) != s[8] || (s[4] & 0x9F) != 0x1F) return false;
  t = (int16_t)(s[1] << 8 | s[0]) / 16.0f;
  return t != 85.0f && t > -55 && t < 125;   // 85.0: the power-on value, before any conversion
}

static void task(void *) {
  uint32_t lastScan = 0, convStart = 0;
  bool converting = false;
  TickType_t wake = xTaskGetTickCount();
  for (;;) {
    vTaskDelayUntil(&wake, pdMS_TO_TICKS(50));
    // the battery, averaged over about 2 s; a pack plugged in jumps straight there
    float v = analogReadMilliVolts(PIN_VBAT) * ratio / 1000.0f;
    vbatF = fabsf(v - vbatF) > 2.0f ? v : vbatF + (v - vbatF) * 0.025f;

    uint32_t now = millis();
    if (rescanAsked || (found == 0 && now - lastScan > 10000)) {
      uint8_t tmp[Sensors::MAX][8];
      int n = search(tmp, Sensors::MAX);
      memcpy(roms, tmp, sizeof tmp);
      for (int i = 0; i < Sensors::MAX; i++) readAt[i] = 0;
      found = n;
      rescanAsked = false;
      lastScan = now;
      converting = false;
    }
    if (found == 0) continue;
    if (!converting) {   // every sensor converts at once (skip ROM), 750 ms at 12 bits
      if (owReset()) {
        owWrite(0xCC);
        owWrite(0x44);
        converting = true;
        convStart = now;
      }
    } else if (now - convStart >= 800) {
      for (int i = 0; i < found; i++) {
        float t;
        if (readTemp(roms[i], t)) {
          temps[i] = t;
          readAt[i] = now ? now : 1;
        }
      }
      converting = false;
      wake = xTaskGetTickCount();   // the reads took a while: don't hurry to catch up
    }
  }
}

void Sensors::begin() {
  Preferences p;
  p.begin("rocky", false);
  float r = p.getFloat("vr", VBAT_RATIO);
  p.end();
  ratio = (r > 3 && r < 10) ? r : VBAT_RATIO;
  gpio_reset_pin(OW);
  gpio_set_direction(OW, GPIO_MODE_INPUT_OUTPUT_OD);
  gpio_set_pull_mode(OW, GPIO_PULLUP_ONLY);   // a backup for the 4.7 kOhm: a missing sensor reads as none
  gpio_set_level(OW, 1);
  pinMode(PIN_VBAT, INPUT);
  vbatF = analogReadMilliVolts(PIN_VBAT) * ratio / 1000.0f;
  xTaskCreatePinnedToCore(task, "sensors", 4096, nullptr, 1, nullptr, 0);
  // the first search runs in the task; give it a moment so count() is right at boot
  for (uint32_t t = millis(); rescanAsked && millis() - t < 500;) delay(10);
}

int Sensors::count() const { return found; }

float Sensors::temp(int i) const {
  if (i < 0 || i >= found || !readAt[i] || millis() - readAt[i] > 5000) return NAN;
  return temps[i];
}

float Sensors::hottest() const {
  float h = NAN;
  for (int i = 0; i < found; i++) {
    float t = temp(i);
    if (!isnan(t) && (isnan(h) || t > h)) h = t;
  }
  return h;
}

void Sensors::romId(int i, char *out) const {
  for (int k = 0; k < 8; k++) sprintf(out + 2 * k, "%02X", roms[i][k]);
}

void Sensors::rescan() { rescanAsked = true; }

float Sensors::vbat() const { return vbatF; }

float Sensors::vbatRatio() const { return ratio; }

void Sensors::setVbatRatio(float r) {
  if (!(r > 3 && r < 10)) return;
  vbatF = vbatF * r / ratio;
  ratio = r;
  Preferences p;
  p.begin("rocky", false);
  p.putFloat("vr", r);
  p.end();
}
