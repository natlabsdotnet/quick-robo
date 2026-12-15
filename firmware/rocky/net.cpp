#include "net.h"

#include <ESPmDNS.h>
#include <WiFi.h>
#include <WiFiUdp.h>

#include "config.h"

static WiFiUDP udp;
static char pkt[512];
static int pktLen = 0, pktPos = 0;
static IPAddress peer;
static uint16_t peerPort = 0;
static bool station = false;

void Net::begin() {
  station = strlen(WIFI_STA_SSID) > 0;
  if (station) {
    WiFi.mode(WIFI_STA);
    WiFi.setAutoReconnect(true);
    WiFi.begin(WIFI_STA_SSID, WIFI_STA_PASS);
  } else {
    WiFi.mode(WIFI_AP);
    WiFi.softAP(WIFI_AP_SSID, WIFI_AP_PASS);
  }
  WiFi.setSleep(false);   // replies within a few ms
  udp.begin(UDP_PORT);
  MDNS.begin("rocky");    // rocky.local
}

bool Net::poll(char *line, size_t max) {
  if (pktPos >= pktLen) {
    if (udp.parsePacket() <= 0) return false;
    peer = udp.remoteIP();
    peerPort = udp.remotePort();
    pktLen = udp.read(pkt, sizeof pkt - 1);
    if (pktLen < 0) pktLen = 0;
    pktPos = 0;
  }
  size_t k = 0;
  while (pktPos < pktLen && pkt[pktPos] != '\n' && pkt[pktPos] != '\r') {
    if (k < max - 1) line[k++] = pkt[pktPos];
    pktPos++;
  }
  while (pktPos < pktLen && (pkt[pktPos] == '\n' || pkt[pktPos] == '\r')) pktPos++;
  line[k] = 0;
  return true;
}

void Net::reply(const char *s, size_t n) {
  if (!n || !peerPort) return;
  udp.beginPacket(peer, peerPort);
  udp.write((const uint8_t *)s, n);
  udp.endPacket();
}

void Net::info(Print &out) {
  if (station)
    out.printf("Wi-Fi: joining \"%s\": %s, %s, UDP port %d (rocky.local)\n", WIFI_STA_SSID,
               WiFi.status() == WL_CONNECTED ? "connected" : "not connected", WiFi.localIP().toString().c_str(),
               UDP_PORT);
  else
    out.printf("Wi-Fi: own network \"%s\", %s, UDP port %d, %d connected\n", WIFI_AP_SSID,
               WiFi.softAPIP().toString().c_str(), UDP_PORT, WiFi.softAPgetStationNum());
}
