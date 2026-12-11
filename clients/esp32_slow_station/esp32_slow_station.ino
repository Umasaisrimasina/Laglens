// Slow 802.11b station for scenario S4 (Wi-Fi airtime hog), spec 06 task 8.
// Joins the 2.4 GHz test SSID, forces the radio to 802.11b only (1-11 Mbit/s, so each
// frame occupies the air for a long time), then downloads from a TCP source on the PC
// continuously. Reconnects if anything drops. Credentials come from secrets.h (git-ignored).
#include <WiFi.h>
#include <esp_wifi.h>
#include "secrets.h"

static uint8_t buf[1460];
static uint32_t lastReport = 0;
static uint64_t bytes = 0;

static void joinWifi() {
  WiFi.mode(WIFI_STA);
  // 802.11b only: this is the point of the sketch (airtime hog).
  esp_wifi_set_protocol(WIFI_IF_STA, WIFI_PROTOCOL_11B);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  Serial.print("joining");
  while (WiFi.status() != WL_CONNECTED) { delay(300); Serial.print("."); }
  Serial.printf("\nconnected, ip %s, rssi %d dBm\n", WiFi.localIP().toString().c_str(), WiFi.RSSI());
}

void setup() {
  Serial.begin(115200);
  delay(500);
  joinWifi();
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) { joinWifi(); }
  WiFiClient c;
  if (!c.connect(SERVER_IP, SERVER_PORT)) {
    Serial.println("server not reachable, retry in 2 s");
    delay(2000);
    return;
  }
  Serial.println("downloading");
  while (c.connected() && WiFi.status() == WL_CONNECTED) {
    int n = c.read(buf, sizeof(buf));
    if (n > 0) bytes += n;
    if (millis() - lastReport > 5000) {
      Serial.printf("%llu bytes so far\n", (unsigned long long)bytes);
      lastReport = millis();
    }
  }
  c.stop();
}
