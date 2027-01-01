// M5Stack TimerCamera-X U082-X / ESP32 Arduino 2.0.17
#include <Arduino.h>
#include <esp_camera.h>
#include <WiFi.h>
#include <WebServer.h>
#include <Preferences.h>
#include <esp_system.h>
#include <esp_wifi.h>
#include "pilot.h"
WebServer http(80);
HardwareSerial motorPort(2);
String nonce;
uint32_t last=0, lastAck=0;
bool ready=false;
char command='X', report='?';
uint8_t seq=0;
String randomKey() {
  char s[25];
  snprintf(s,sizeof(s),"%08x%08x%08x",esp_random(),esp_random(),esp_random());
  return String(s);
}
// Start, sequence, ASCII command, complemented command, check, end.
void sendDrive(char c){
  ++seq;
  uint8_t b[]={0xa5,seq,uint8_t(c),uint8_t(~c),uint8_t(seq^c^0x5a),0x0a};
  motorPort.write(b,6);
}
bool alive(){return report=='K' && uint32_t(millis()-lastAck)<350;}
void stopDrive(){command='X';sendDrive('X');}
void setup(){
  pinMode(33,OUTPUT);digitalWrite(33,HIGH);
  Serial.begin(115200);
  motorPort.begin(19200,SERIAL_8N1,4,13);
  stopDrive();
  camera_config_t c={};
  c.pin_d0=32;c.pin_d1=35;c.pin_d2=34;c.pin_d3=5;
  c.pin_d4=39;c.pin_d5=18;c.pin_d6=36;c.pin_d7=19;
  c.pin_xclk=27;c.pin_pclk=21;c.pin_vsync=22;c.pin_href=26;
  c.pin_sccb_sda=25;c.pin_sccb_scl=23;c.pin_pwdn=-1;c.pin_reset=15;
  c.xclk_freq_hz=20000000;c.ledc_channel=LEDC_CHANNEL_0;c.ledc_timer=LEDC_TIMER_0;
  c.pixel_format=PIXFORMAT_JPEG;c.frame_size=FRAMESIZE_QVGA;c.jpeg_quality=14;
  c.fb_count=psramFound()?2:1;c.grab_mode=CAMERA_GRAB_LATEST;
  c.fb_location=psramFound()?CAMERA_FB_IN_PSRAM:CAMERA_FB_IN_DRAM;
  ready=esp_camera_init(&c)==ESP_OK;
  WiFi.mode(WIFI_AP);
  Preferences prefs;
  prefs.begin("econobot",false);
  String password=prefs.getString("wifi","");
  if(password.length()!=16){password=randomKey().substring(0,16);prefs.putString("wifi",password);}
  prefs.end();
  nonce=randomKey();
  if(!WiFi.softAP("Econobot-E2",password.c_str(),6,0,1)){stopDrive();return;}
  Serial.printf("Econobot-E2  password %s  http://192.168.4.1/  camera %s\n",password.c_str(),ready?"OK":"FAIL");
  http.on("/",HTTP_GET,[]{
    String page=pilot;
    page.replace("__KEY__",nonce);
    http.sendHeader("Cache-Control","no-store");http.send(200,"text/html",page);
  });
  http.on("/frame",HTTP_GET,[]{
    if(!ready){http.send(503,"text/plain","camera offline");return;}
    camera_fb_t *fb=esp_camera_fb_get();
    if(!fb){stopDrive();http.send(503);return;}
    http.sendHeader("Cache-Control","no-store");
    http.setContentLength(fb->len);http.send(200,"image/jpeg","");
    http.client().write(fb->buf,fb->len);
    esp_camera_fb_return(fb);
  });
  http.on("/drive",HTTP_POST,[]{
    String c=http.arg("move");
    if(http.arg("key")!=nonce || c.length()!=1 || !strchr("WASDQEX",c[0])){
      stopDrive();http.send(403);return;
    }
    last=millis();
    command=(ready&&alive())?c[0]:'X';
    sendDrive(command);
    http.send(200,"text/plain",alive()?"Ready":(report=='F'?"Drive fault":"Pico offline"));
  });
  http.begin();
}
void loop(){
  while(motorPort.available()){
    char r=motorPort.read();
    if(r=='K' || r=='F'){report=r;lastAck=millis();}
  }
  if(command!='X' && (uint32_t(millis()-last)>220 || !alive() || !WiFi.softAPgetStationNum()))stopDrive();
  http.handleClient();
  delay(1);
}
