// AI-Thinker ESP32-CAM (B14). This board has no drive or actuator interface.
#include <Arduino.h>
#include <Preferences.h>
#include <WiFi.h>
#include <esp_camera.h>
#include <esp_http_server.h>
#include <esp_timer.h>
#include <esp_wifi.h>
#include "frame.h"

namespace {
extern const uint8_t page[] asm("_binary_web_b14_html_start");
extern const uint8_t pageEnd[] asm("_binary_web_b14_html_end");
b14::Gate gate;
b14::Compression compression;
int64_t lastRequest = 0;
char boot[9];

[[noreturn]] void stop(const char *why) {
    WiFi.mode(WIFI_OFF);
    Serial.printf("B14 stopped (%s)\n", why);
    for (;;) delay(1000);
}

void sensor() {
    pinMode(4, OUTPUT);
    digitalWrite(4, LOW);
    if (!psramFound()) stop("PSRAM");
    camera_config_t c{};
    c.pin_pwdn = 32;
    c.pin_reset = -1;
    c.pin_xclk = 0;
    c.pin_sccb_sda = 26;
    c.pin_sccb_scl = 27;
    c.pin_d0 = 5;
    c.pin_d1 = 18;
    c.pin_d2 = 19;
    c.pin_d3 = 21;
    c.pin_d4 = 36;
    c.pin_d5 = 39;
    c.pin_d6 = 34;
    c.pin_d7 = 35;
    c.pin_vsync = 25;
    c.pin_href = 23;
    c.pin_pclk = 22;
    c.xclk_freq_hz = 20000000;
    c.ledc_timer = LEDC_TIMER_0;
    c.ledc_channel = LEDC_CHANNEL_0;
    c.pixel_format = PIXFORMAT_JPEG;
    c.frame_size = FRAMESIZE_QVGA;
    c.jpeg_quality = b14::initialQuality;
    c.fb_location = CAMERA_FB_IN_PSRAM;
    c.fb_count = 2;
    c.grab_mode = CAMERA_GRAB_LATEST;
    if (esp_camera_init(&c) != ESP_OK) stop("camera initialization");
    auto *s = esp_camera_sensor_get();
    if (!s || s->id.PID != OV2640_PID) stop("expected OV2640");
}

esp_err_t view(httpd_req_t *req) {
    httpd_resp_set_type(req, "text/html; charset=utf-8");
    httpd_resp_set_hdr(req, "Cache-Control", "no-store");
    httpd_resp_set_hdr(req, "X-Frame-Options", "DENY");
    return httpd_resp_send(req, reinterpret_cast<const char *>(page), pageEnd - page);
}

void release(camera_fb_t *f, bool adjust) {
    esp_camera_fb_return(f);
    if (adjust) {
        auto *s = esp_camera_sensor_get();
        if (s->set_quality(s, compression.quality)) stop("JPEG quality");
    }
}

esp_err_t image(httpd_req_t *req) {
    httpd_resp_set_hdr(req, "Cache-Control", "no-store");
    // One request handler at a time. Do not queue encodes or retain a
    // pointer after returning it to the driver, even on a disconnected peer.
    const int64_t requested = esp_timer_get_time();
    if (lastRequest && requested - lastRequest < 105000) {
        httpd_resp_set_status(req, "429 Too Many Requests");
        return httpd_resp_sendstr(req, "One viewer only");
    }
    lastRequest = requested;
    camera_fb_t *f = esp_camera_fb_get();
    if (f) {
        int64_t stamp = int64_t(f->timestamp.tv_sec)*1000000 + f->timestamp.tv_usec;
        int64_t now = esp_timer_get_time();
        const bool adjust = f->format == PIXFORMAT_JPEG && compression.adjust(f->len);
        const bool large = f->len > b14::maxBytes;
        if (f->format == PIXFORMAT_JPEG &&
            gate.accept(f->buf, f->len, f->width, f->height, stamp, now)) {
            char capture[24], age[12];
            snprintf(capture, sizeof(capture), "%lld", (long long)stamp);
            snprintf(age, sizeof(age), "%u", unsigned(now - stamp));
            httpd_resp_set_type(req, "image/jpeg");
            httpd_resp_set_hdr(req, "X-B14-Boot", boot);
            httpd_resp_set_hdr(req, "X-Capture-Us", capture);
            httpd_resp_set_hdr(req, "X-Age-Us", age);
            esp_err_t result = httpd_resp_send(req, reinterpret_cast<const char *>(f->buf), f->len);
            release(f, adjust);
            return result;
        }
        release(f, adjust);
        if (large) {
            httpd_resp_set_status(req, "503 Service Unavailable");
            return httpd_resp_sendstr(req, "JPEG exceeds video budget");
        }
    }
    httpd_resp_set_status(req, "503 Service Unavailable");
    return httpd_resp_sendstr(req, "No fresh capture");
}

void serve() {
    httpd_handle_t server = nullptr;
    httpd_config_t config = HTTPD_DEFAULT_CONFIG();
    config.lru_purge_enable = true;
    config.max_open_sockets = 3;
    config.send_wait_timeout = 1;
    config.recv_wait_timeout = 2;
    if (httpd_start(&server, &config) != ESP_OK) stop("HTTP");
    httpd_uri_t route{};
    route.method = HTTP_GET;
    route.uri = "/";
    route.handler = view;
    if (httpd_register_uri_handler(server, &route) != ESP_OK) stop("viewer");
    route.uri = "/frame.jpg";
    route.handler = image;
    if (httpd_register_uri_handler(server, &route) != ESP_OK) stop("frames");
}
}

void setup() {
    Serial.begin(115200);
    sensor();
    WiFi.persistent(false);
    // Start the radio before drawing entropy. A per-camera password allows
    // reconnection after a battery swap without dismantling the carrier.
    if (!WiFi.mode(WIFI_STA)) stop("radio");
    Preferences db;
    if (!db.begin("titan-video", false)) stop("NVS");
    String pass = db.getString("key", "");
    if (!pass.length()) {
        char key[25];
        snprintf(key, sizeof(key), "%08x%08x%08x", unsigned(esp_random()),
                 unsigned(esp_random()), unsigned(esp_random()));
        if (db.putString("key", key) != 24) stop("key storage");
        pass = key;
    }
    db.end();
    if (pass.length() != 24) stop("key format");
    snprintf(boot, sizeof(boot), "%08x", unsigned(esp_random()));
    char name[24];
    snprintf(name, sizeof(name), "TitanCam-%06X", unsigned(ESP.getEfuseMac() >> 24) & 0xffffff);
    IPAddress ip(192,168,9,1);
    if (!WiFi.mode(WIFI_AP) || !WiFi.softAP(name, pass.c_str(), 1, false, 1) ||
        !WiFi.softAPConfig(ip, ip, IPAddress(255,255,255,0), IPAddress(192,168,9,2)) ||
        !WiFi.setTxPower(WIFI_POWER_8_5dBm) ||
        esp_wifi_set_bandwidth(WIFI_IF_AP, WIFI_BW_HT20) != ESP_OK) stop("video AP");
    serve();
    Serial.printf("Video only  %s  WPA2 key %s  http://192.168.9.1/\n", name, pass.c_str());
}

void loop() { delay(1000); }
