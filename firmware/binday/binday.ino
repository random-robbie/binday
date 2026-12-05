#include <ESP8266WiFi.h>
#include <ESP8266WebServer.h>
#include <NTPClient.h>
#include <WiFiUDP.h>
#include <EEPROM.h>
#include "secrets.h"   // #define WIFI_SSID / WIFI_PASS — see secrets.h.example

// LED 1 — Green bin:  R=GPIO5(D1), G=GPIO4(D2),  B=GPIO14(D5)
#define L1_R  5
#define L1_G  4
#define L1_B  14

// LED 2 — Grey bin:   R=GPIO12(D6), G=GPIO13(D7), B=GPIO16(D0)
// NOTE: GPIO16 has no PWM — blue channel is digital only
#define L2_R  12
#define L2_G  13
#define L2_B  16

// EEPROM layout (3 bytes)
#define EEPROM_SIZE   4
#define ADDR_NEXT     0   // 0 = green next, 1 = grey next
#define ADDR_FLIP_LO  1   // uint16_t: epoch day of last auto-flip (low byte)
#define ADDR_FLIP_HI  2   //                                        (high byte)

ESP8266WebServer server(80);
WiFiUDP         ntpUDP;
NTPClient       timeClient(ntpUDP, "pool.ntp.org", 0, 3600000);

bool     nextIsRecycling = false;
uint16_t lastFlipDay     = 0;

// ── persistence ──────────────────────────────────────────────────────────────

void saveState() {
  EEPROM.write(ADDR_NEXT,    nextIsRecycling ? 1 : 0);
  EEPROM.write(ADDR_FLIP_LO, lastFlipDay & 0xFF);
  EEPROM.write(ADDR_FLIP_HI, (lastFlipDay >> 8) & 0xFF);
  EEPROM.commit();
}

void loadState() {
  nextIsRecycling = EEPROM.read(ADDR_NEXT) == 1;
  lastFlipDay = (uint16_t)EEPROM.read(ADDR_FLIP_LO)
              | ((uint16_t)EEPROM.read(ADDR_FLIP_HI) << 8);
}

// ── time helpers ─────────────────────────────────────────────────────────────

uint16_t epochDay() {
  return (uint16_t)(timeClient.getEpochTime() / 86400UL);
}

// 0=Sun 1=Mon 2=Tue 3=Wed 4=Thu 5=Fri 6=Sat
int dayOfWeek() {
  return timeClient.getDay();
}

// ── LEDs ─────────────────────────────────────────────────────────────────────

void setLED1(uint8_t r, uint8_t g, uint8_t b) {
  analogWrite(L1_R, r);
  analogWrite(L1_G, g);
  analogWrite(L1_B, b);
}

void setLED2(uint8_t r, uint8_t g, uint8_t b) {
  analogWrite(L2_R, r);
  analogWrite(L2_G, g);
  digitalWrite(L2_B, b > 0 ? HIGH : LOW);  // GPIO16 digital only
}

void applyLEDs() {
  if (!nextIsRecycling) {
    setLED1(0, 220, 0);    // green bin — green
    setLED2(0,   0, 0);
  } else {
    setLED1(0,   0, 0);
    setLED2(70, 60, 1);    // grey bin — dim warm white (closest to grey with digital blue)
  }
}

// ── auto-flip on Wednesday ───────────────────────────────────────────────────

void checkAutoFlip() {
  if (!timeClient.update()) return;

  if (dayOfWeek() == 3) {                   // Wednesday
    uint16_t today = epochDay();
    if (today > lastFlipDay + 6) {          // hasn't flipped this week yet
      nextIsRecycling = !nextIsRecycling;
      lastFlipDay = today;
      saveState();
      applyLEDs();
      Serial.println("Auto-flipped bin indicator");
    }
  }
}

// ── web UI ───────────────────────────────────────────────────────────────────

static const char SVG_GREEN[] PROGMEM =
  "<svg viewBox='0 0 60 102' width='80' height='136'>"
  "<rect x='21' y='1' width='18' height='8' rx='3.5' fill='#1a6a1a'/>"
  "<rect x='3' y='9' width='54' height='13' rx='3' fill='#28922a'/>"
  "<rect x='6' y='22' width='48' height='66' rx='4' fill='#33cc44'/>"
  "<rect x='6' y='36' width='48' height='3' rx='1' fill='#1a6a1a' opacity='0.35'/>"
  "<rect x='6' y='51' width='48' height='3' rx='1' fill='#1a6a1a' opacity='0.35'/>"
  "<rect x='6' y='66' width='48' height='3' rx='1' fill='#1a6a1a' opacity='0.35'/>"
  "<circle cx='17' cy='94' r='7' fill='#111'/>"
  "<circle cx='43' cy='94' r='7' fill='#111'/>"
  "<circle cx='17' cy='94' r='2.5' fill='#3a3a3a'/>"
  "<circle cx='43' cy='94' r='2.5' fill='#3a3a3a'/>"
  "</svg>";

static const char SVG_GREY[] PROGMEM =
  "<svg viewBox='0 0 60 102' width='80' height='136'>"
  "<rect x='21' y='1' width='18' height='8' rx='3.5' fill='#444'/>"
  "<rect x='3' y='9' width='54' height='13' rx='3' fill='#666'/>"
  "<rect x='6' y='22' width='48' height='66' rx='4' fill='#8a8a8a'/>"
  "<rect x='6' y='36' width='48' height='3' rx='1' fill='#444' opacity='0.4'/>"
  "<rect x='6' y='51' width='48' height='3' rx='1' fill='#444' opacity='0.4'/>"
  "<rect x='6' y='66' width='48' height='3' rx='1' fill='#444' opacity='0.4'/>"
  "<circle cx='17' cy='94' r='7' fill='#111'/>"
  "<circle cx='43' cy='94' r='7' fill='#111'/>"
  "<circle cx='17' cy='94' r='2.5' fill='#3a3a3a'/>"
  "<circle cx='43' cy='94' r='2.5' fill='#3a3a3a'/>"
  "</svg>";

String statusPage() {
  const char* days[] = {
    "Sunday","Monday","Tuesday","Wednesday","Thursday","Friday","Saturday"
  };
  int dow = dayOfWeek();

  const char* cls1 = !nextIsRecycling ? " active" : "";
  const char* cls2 =  nextIsRecycling ? " active" : "";
  const char* lbl1 = !nextIsRecycling ? "NEXT TUESDAY" : "&nbsp;";
  const char* lbl2 =  nextIsRecycling ? "NEXT TUESDAY" : "&nbsp;";

  String h;
  h.reserve(3200);

  h += "<!DOCTYPE html><html lang='en'><head>"
       "<meta charset='utf-8'>"
       "<meta name='viewport' content='width=device-width,initial-scale=1'>"
       "<title>Bin Day &mdash; Wirral</title>"
       "<meta name='description' content='Bin collection day indicator for Wirral Council. Shows which bin is out next Tuesday.'>"
       "<meta name='theme-color' content='#1a1a1a'>"
       "<meta name='apple-mobile-web-app-capable' content='yes'>"
       "<meta name='apple-mobile-web-app-title' content='Bin Day'>"
       "<meta name='apple-mobile-web-app-status-bar-style' content='black-translucent'>"
       "<meta property='og:title' content='Bin Day'>"
       "<meta property='og:description' content='Wirral bin collection indicator'>"
       "<meta property='og:type' content='website'>"
       "<style>"
       "*{box-sizing:border-box;margin:0;padding:0}"
       "body{font-family:system-ui,sans-serif;background:#0d0d0d;color:#e8e8e8;"
            "min-height:100vh;display:flex;align-items:center;justify-content:center}"
       ".card{background:#1a1a1a;border-radius:16px;padding:28px 20px;"
              "max-width:400px;width:100%;text-align:center}"
       "h1{font-size:1.1em;opacity:.4;letter-spacing:.12em;text-transform:uppercase;margin-bottom:4px}"
       ".today{font-size:.78em;opacity:.28;margin-bottom:22px}"
       ".bins{display:flex;gap:16px;justify-content:center;margin-bottom:22px}"
       ".bin{flex:1;padding:16px 6px 12px;border-radius:14px;"
            "border:2px solid #252525;opacity:.2;transition:opacity .3s}"
       ".bin.active{opacity:1}"
       ".bin svg{display:block;margin:0 auto 8px}"
       ".bin-name{font-size:.9em;font-weight:700;margin-bottom:5px}"
       ".next-tag{font-size:.65em;letter-spacing:.06em;opacity:.65;min-height:.9em}"
       "hr{border:none;border-top:1px solid #252525;margin-bottom:17px}"
       ".hint{font-size:.78em;opacity:.42;margin-bottom:11px}"
       "form button{display:block;width:100%;padding:12px;border-radius:9px;"
                   "font-size:.88em;cursor:pointer;margin-bottom:9px;font-weight:600;border:1px solid}"
       ".btn-g{background:#1a4a1a;color:#66dd66;border-color:#33bb33}"
       ".btn-grey{background:#252525;color:#aaa;border-color:#555}"
       ".footer{font-size:.67em;opacity:.2;margin-top:12px}"
       "</style></head><body><div class='card'>"
       "<h1>Bin Day</h1>"
       "<p class='today'>Today: ";
  h += days[dow];
  h += "</p><div class='bins'>"
       "<div class='bin";
  h += cls1;
  h += "' style='border-color:#33bb33'>";
  h += FPSTR(SVG_GREEN);
  h += "<div class='bin-name' style='color:#33bb33'>Green Bin</div>"
       "<div class='next-tag'>";
  h += lbl1;
  h += "</div></div>"
       "<div class='bin";
  h += cls2;
  h += "' style='border-color:#888'>";
  h += FPSTR(SVG_GREY);
  h += "<div class='bin-name' style='color:#aaa'>Grey Bin</div>"
       "<div class='next-tag'>";
  h += lbl2;
  h += "</div></div>"
       "</div><hr>"
       "<p class='hint'>Which bin went out last Tuesday?</p>"
       "<form action='/set' method='get'>"
       "<button class='btn-g' name='next' value='recycling'>"
         "Green went last &rarr; Grey is next</button>"
       "<button class='btn-grey' name='next' value='green'>"
         "Grey went last &rarr; Green is next</button>"
       "</form>"
       "<p class='footer'>Auto-flips each Wednesday &middot; ";
  h += WiFi.localIP().toString();
  h += "</p></div></body></html>";
  return h;
}

// ── setup / loop ─────────────────────────────────────────────────────────────

void setup() {
  Serial.begin(115200);
  Serial.println("\nBin Day starting...");

  EEPROM.begin(EEPROM_SIZE);
  loadState();

  pinMode(L1_R, OUTPUT); pinMode(L1_G, OUTPUT); pinMode(L1_B, OUTPUT);
  pinMode(L2_R, OUTPUT); pinMode(L2_G, OUTPUT); pinMode(L2_B, OUTPUT);
  setLED1(0, 0, 0); setLED2(0, 0, 0);

  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  Serial.print("Connecting");
  while (WiFi.status() != WL_CONNECTED) {
    delay(400);
    Serial.print('.');
  }
  Serial.print("\nIP: ");
  Serial.println(WiFi.localIP());

  timeClient.begin();
  timeClient.update();

  server.on("/", HTTP_GET, []() {
    server.send(200, "text/html", statusPage());
  });

  server.on("/set", HTTP_GET, []() {
    String v = server.arg("next");
    if      (v == "green")      nextIsRecycling = false;
    else if (v == "recycling")  nextIsRecycling = true;
    lastFlipDay = epochDay();
    saveState();
    applyLEDs();
    server.sendHeader("Location", "/");
    server.send(302);
  });

  server.begin();
  applyLEDs();
  checkAutoFlip();
  Serial.println("Ready.");
}

unsigned long lastCheck = 0;

void loop() {
  server.handleClient();

  if (millis() - lastCheck > 60000UL) {
    checkAutoFlip();
    lastCheck = millis();
  }
}
