// The fan spins one way, rests, then spins the other way.
int speedPin = 5;      // how fast
int oneWay = 4;        // this way
int otherWay = 3;      // that way

void setup() {
  pinMode(speedPin, OUTPUT);
  pinMode(oneWay, OUTPUT);
  pinMode(otherWay, OUTPUT);
}

void loop() {
  turn(255, 0);        // one way, full speed
  delay(3000);
  turn(0, 0);          // rest
  delay(1000);
  turn(0, 255);        // the other way, full speed
  delay(3000);
  turn(0, 0);          // rest
  delay(1000);
}

// Give one number for each direction, from 0 (off) to 255 (full).
void turn(int a, int b) {
  digitalWrite(oneWay, a > 0);
  digitalWrite(otherWay, b > 0);
  analogWrite(speedPin, max(a, b));
}
