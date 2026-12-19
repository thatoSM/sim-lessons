// Lesson 14: firmware for a tiny "robot brain" on an Arduino Uno (runs in the Wokwi web simulator).
// It speaks the same line protocol as mcu_protocol.py, so the ROS 2 side can talk to it over USB serial.
//
//   host -> board:  W <left> <right>   wheel speeds in mm/s (whole numbers, -400..400)
//                   T                  ask for the wheel tick counters
//                   D                  ask for the distance ahead in cm
//                   S                  stop now
//                   V                  version
//   board -> host:  OK | T <left> <right> | D <cm> | V robot_fw 1 | E <reason>
//
// Wokwi has no motors, so two LEDs stand in for them: brightness = speed, a second LED lights for reverse.
// The "encoders" are pretend: the board counts the ticks a real wheel would make at the commanded speed.

const int LEFT_PWM = 9, LEFT_REV = 8, RIGHT_PWM = 10, RIGHT_REV = 7;
const int TRIG = 3, ECHO = 2;

const int MAX_MM_S = 400;             // never accept more than this, whatever the host says
const unsigned long WATCHDOG_MS = 500;  // no "W" for this long: stop (the host crashed or the cable fell out)
const int STOP_CM = 15;               // closer than this: refuse to drive forward
const float TICKS_PER_MM = 20.0 / 207.0;  // 20 ticks per turn of a wheel with 33 mm radius (207 mm round)

int target[2] = {0, 0};
float ticks[2] = {0, 0};
unsigned long lastCmd = 0, lastStep = 0, lastRange = 0;
int rangeCm = 400;
char line[32];
int len = 0;

void applyOutputs() {
  int pwmPin[2] = {LEFT_PWM, RIGHT_PWM};
  int revPin[2] = {LEFT_REV, RIGHT_REV};
  for (int i = 0; i < 2; i++) {
    analogWrite(pwmPin[i], map(abs(target[i]), 0, MAX_MM_S, 0, 255));
    digitalWrite(revPin[i], target[i] < 0 ? HIGH : LOW);
  }
}

void stopNow() {
  target[0] = target[1] = 0;
  applyOutputs();
}

int measureCm() {
  digitalWrite(TRIG, LOW);
  delayMicroseconds(2);
  digitalWrite(TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG, LOW);
  unsigned long us = pulseIn(ECHO, HIGH, 30000UL);  // WHY a timeout: no echo must not freeze the loop
  return us == 0 ? 400 : (int)(us / 58);
}

void handleLine(char *s) {
  if (s[0] == 'W') {
    long l, r;
    if (sscanf(s + 1, "%ld %ld", &l, &r) != 2) { Serial.println(F("E bad_args")); return; }
    target[0] = constrain(l, -MAX_MM_S, MAX_MM_S);
    target[1] = constrain(r, -MAX_MM_S, MAX_MM_S);
    lastCmd = millis();
    Serial.println(F("OK"));
  } else if (s[0] == 'T') {
    Serial.print(F("T "));
    Serial.print((long)ticks[0]);
    Serial.print(' ');
    Serial.println((long)ticks[1]);
  } else if (s[0] == 'D') {
    Serial.print(F("D "));
    Serial.println(rangeCm);
  } else if (s[0] == 'S') {
    stopNow();
    Serial.println(F("OK"));
  } else if (s[0] == 'V') {
    Serial.println(F("V robot_fw 1"));
  } else {
    Serial.println(F("E unknown"));
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(LEFT_REV, OUTPUT);
  pinMode(RIGHT_REV, OUTPUT);
  pinMode(TRIG, OUTPUT);
  pinMode(ECHO, INPUT);
  stopNow();
  lastCmd = lastStep = millis();
}

void loop() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') {
      if (len > 0) { line[len] = 0; handleLine(line); len = 0; }
    } else if (len < (int)sizeof(line) - 1) {
      line[len++] = c;
    } else {
      len = 0;  // line too long: throw it away
      Serial.println(F("E too_long"));
    }
  }
  unsigned long now = millis();
  if (now - lastRange >= 100) { rangeCm = measureCm(); lastRange = now; }
  // Safety reflexes live HERE, on the board, because the board reacts in milliseconds and the PC may be late
  if (now - lastCmd > WATCHDOG_MS && (target[0] != 0 || target[1] != 0)) stopNow();
  if (rangeCm < STOP_CM && (target[0] > 0 || target[1] > 0)) stopNow();
  if (now - lastStep >= 20) {
    float dt = (now - lastStep) / 1000.0;
    for (int i = 0; i < 2; i++) ticks[i] += target[i] * dt * TICKS_PER_MM;  // mm/s x s x ticks/mm
    lastStep = now;
    applyOutputs();
  }
}
