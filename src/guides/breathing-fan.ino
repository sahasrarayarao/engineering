// The fan speeds up and slows down. The computer shows the speed number.
int lowest = 0;        // change this number after you find where the fan stops

void setup() {
  pinMode(5, OUTPUT);
  pinMode(4, OUTPUT);
  pinMode(3, OUTPUT);
  digitalWrite(4, HIGH);   // always the same way
  digitalWrite(3, LOW);
  Serial.begin(9600);
  analogWrite(5, 255);     // a big push to get going
  delay(1000);
}

void loop() {
  for (int s = 255; s > lowest; s = s - 5) {   // slower and slower
    go(s);
  }
  for (int s = lowest; s < 255; s = s + 5) {   // faster and faster
    go(s);
  }
}

void go(int s) {
  analogWrite(5, s);
  Serial.println(s);
  delay(200);
}
