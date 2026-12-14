#include <Wire.h>
#include <Adafruit_Sensor.h>
#include <Adafruit_ADXL345_U.h>

Adafruit_ADXL345_Unified sensor(345);
uint32_t nextSample;

void setup() {
  Serial.begin(115200);
  Wire.begin(21, 22);  // sda and scl on esp32
  if (!sensor.begin()) {
    while (true) {
      Serial.println("ADXL345 unavailable");
      delay(1000);
    }
  }
  sensor.setRange(ADXL345_RANGE_2_G);
  sensor.setDataRate(ADXL345_DATARATE_50_HZ);
  nextSample = micros();
}

void loop() {
  // one acceleration triple every 20 ms
  if ((int32_t)(micros() - nextSample) < 0) {
    delay(1);
    return;
  }
  nextSample += 20000;
  sensors_event_t event;
  sensor.getEvent(&event);
  Serial.printf("%.4f,%.4f,%.4f\n", event.acceleration.x,
                event.acceleration.y, event.acceleration.z);
}
