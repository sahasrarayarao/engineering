"""The wiring of every idea. Checked against the pin numbers in the kit's programs.

parts:  name -> (kind, x, y, turn, label). The UNO is always at 0, 0 and is 411 by 303.
wires:  "part.pin > part.pin", in the order to build them.
schematic: see tools/schematic.py
"""
UNO = ("uno", 0, 0)
G, V = "@gnd", "@+5V"


def module(name, kind, x, y, pairs, box=None, turn=0, label="", more=None, extra=(), links=()):
    """One module wired straight to the UNO. pairs: "uno pin=module pin". """
    pairs = [p.split("=") for p in pairs.split()]
    pairs = [(a, b.replace("~", " ")) for a, b in pairs]
    return dict(parts={"uno": UNO, name: (kind, x, y, turn, label), **(more or {})},
                wires=[f"uno.{a} > {name}.{b}" for a, b in pairs] + list(extra),
                schematic=["UNO", [(a.split(".")[0] if a.startswith("GND") else a, [], b) for a, b in pairs] + list(links), box or name])


# The 74HC595 circuits share the same chip connections.
def chip595(data, clock, latch, low):
    return [f"uno.{data} > chip.DS", f"uno.{clock} > chip.SHCP", f"uno.{latch} > chip.STCP", "uno.5V > plus.t1",
            f"uno.GND.3 > {low}", "plus.b4 > chip.VCC", "plus.b7 > chip.MR", "ground.b6 > chip.OE", "ground.t8 > chip.GND"]


def links595(data, clock, latch):
    return [(data, [], "DS data"), (clock, [], "SHCP clock"), (latch, [], "STCP latch"), (V, [], "VCC"), (V, [], "MR"), (G, [], "OE"), (G, [], "GND")]


def eight_lights():
    parts = {"uno": UNO, "plus": ("rail+8", 840, -130), "chip": ("74hc595", 860, 20), "ground": ("rail-18x54", 560, 570)}
    wires = ["uno.12 > chip.DS", "uno.9 > chip.SHCP", "uno.11 > chip.STCP", "uno.5V > plus.t1", "uno.GND.3 > ground.b1",
             "plus.b3 > chip.VCC", "plus.b7 > chip.MR", "ground.t18 > chip.OE", "ground.t16 > chip.GND"]
    for k in range(8):
        parts[f"resistor_{k}"] = ("r220", 580 + k * 108, 270, 90)
        parts[f"LED_{k}"] = ("led-red", 551 + k * 108, 400, 0)
    for k in range(8):
        wires += [f"chip.Q{k} > resistor_{k}.1", f"resistor_{k}.2 > LED_{k}.A", f"LED_{k}.C > ground.t{1 + 2 * k}"]
    return parts, wires, ["UNO", links595("12", "9", "11"), "74HC595", [(f"Q{k}", ["R:220 Ω", "LED:"], G) for k in range(8)]]


def lcd_links(): return [("7", [], "RS"), ("8", [], "E"), ("9", [], "D4"), ("10", [], "D5"), ("11", [], "D6"), ("12", [], "D7"),
                         (V, [], "VDD"), (V, [], "A (light +)"), (G, [], "VSS"), (G, [], "RW"), (G, [], "K (light −)"), ("@pot", [], "VO contrast")]


def lcd():
    parts = {"uno": UNO, "screen": ("lcd", 520, -400), "knob": ("pot", 1010, -250, 0), "plus": ("rail+6", 520, 330), "ground": ("rail-8", 520, 410)}
    wires = ["uno.5V > plus.t1", "uno.GND.3 > ground.b1", "uno.7 > screen.RS", "uno.8 > screen.E", "uno.9 > screen.D4", "uno.10 > screen.D5", "uno.11 > screen.D6", "uno.12 > screen.D7",
             "plus.t2 > screen.VDD", "plus.t4 > screen.A", "ground.t1 > screen.VSS", "ground.t7 > screen.RW", "ground.t8 > screen.K",
             "plus.t6 > knob.3", "ground.b8 > knob.1", "knob.wiper > screen.V0"]
    return parts, wires


def make():
    C = {}
    C["led"] = dict(parts={"uno": UNO, "resistor": ("r220", 560, 190), "LED": ("led-red", 710, 90)},
        wires=["uno.5V > resistor.1", "resistor.2 > LED.A", "LED.C > uno.GND.3"], schematic=["UNO", [("5V", ["R:220 Ω", "LED:red"], G), ("GND", [], G)], ""])
    C["serial"] = dict(parts={"computer": ("laptop", -420, 0), "uno": UNO}, wires=["computer.USB > uno.USB"], schematic=None)
    C["buttons"] = dict(parts={"uno": UNO, "resistor": ("r220", 520, -250), "LED": ("led-red", 660, -340), "button_A": ("button", 90, -240), "button_B": ("button", 290, -240), "ground": ("rail-5", 520, -40)},
        wires=["uno.GND.3 > ground.b1", "uno.5 > resistor.1", "resistor.2 > LED.A", "LED.C > ground.t5", "uno.9 > button_A.2.l", "button_A.1.r > ground.t1", "uno.8 > button_B.2.l", "button_B.1.r > ground.t3"],
        schematic=["UNO", [("5", ["R:220 Ω", "LED:red"], G), ("9", ["SW:button A"], G), ("8", ["SW:button B"], G), ("GND", [], G)], ""])
    C["tilt"] = dict(parts={"uno": UNO, "tilt_switch": ("tilt", 300, -190)}, wires=["uno.2 > tilt_switch.2", "uno.GND.1 > tilt_switch.1"], schematic=["UNO", [("2", ["TILT:tilt switch"], G), ("GND", [], G)], ""])
    C["active-buzzer"] = dict(parts={"uno": UNO, "buzzer": ("buzzer", 150, -230)}, wires=["uno.12 > buzzer.+", "uno.GND.1 > buzzer.-"], schematic=["UNO", [("12", ["BUZ:active buzzer"], G), ("GND", [], G)], ""])
    C["passive-buzzer"] = dict(parts={"uno": UNO, "buzzer": ("buzzer", 200, -230)}, wires=["uno.8 > buzzer.+", "uno.GND.1 > buzzer.-"], schematic=["UNO", [("8", ["BUZ:passive buzzer"], G), ("GND", [], G)], ""])
    C["rgb"] = dict(parts={"uno": UNO, "RGB_LED": ("rgb", 640, -10), "red_resistor": ("r220", 510, -210), "green_resistor": ("r220", 510, -160), "blue_resistor": ("r220", 510, -110)},
        wires=["uno.6 > red_resistor.1", "uno.5 > green_resistor.1", "uno.3 > blue_resistor.1", "red_resistor.2 > RGB_LED.R", "green_resistor.2 > RGB_LED.G", "blue_resistor.2 > RGB_LED.B", "RGB_LED.COM > uno.GND.3"],
        schematic=["UNO", [("6", ["R:220 Ω", "LED:red"], G), ("5", ["R:220 Ω", "LED:green"], G), ("3", ["R:220 Ω", "LED:blue"], G), ("GND", [], G)], ""])
    C["water"] = module("sensor", "water", 560, 300, "A0=S 5V=+ GND.3=−", "Water level\nsensor")
    C["sound-sensor"] = module("sensor", "mic", 560, 150, "A0=AO GND.3=GND 5V=VCC 3=DO", "Sound sensor")
    C["joystick"] = module("joystick", "joystick", 560, 260, "GND.3=GND 5V=+5V A0=VRx A1=VRy 2=SW", "Joystick")
    C["motion"] = dict(parts={"uno": UNO, "motion_sensor": ("pir", 160, -330), "resistor": ("r220", 500, -120), "LED": ("led-red", 640, -190)},
        wires=["uno.5V > motion_sensor.VCC", "uno.6 > motion_sensor.OUT", "uno.GND.1 > motion_sensor.GND", "uno.2 > resistor.1", "resistor.2 > LED.A", "LED.C > uno.GND.3"],
        schematic=["UNO", [("5V", [], "VCC"), ("6", [], "OUT"), ("GND", [], "GND"), ("2", ["R:220 Ω", "LED:red"], G)], "Motion sensor\nHC-SR501"])
    C["ultrasonic"] = module("sensor", "sonar", 60, -290, "5V=VCC 11=TRIG 12=ECHO GND.1=GND", "Distance sensor\nHC-SR04")
    C["dht"] = module("weather_sensor", "dht", 560, 60, "2=data 5V=+ GND.3=−", "DHT11")
    C["servo"] = module("servo", "servo", 540, 60, "GND.3=GND 5V=5V 9=signal", "Servo\nSG90")
    C["keypad"] = module("keypad", "keypad", 130, -660, "9=R1 8=R2 7=R3 6=R4 5=C1 4=C2 3=C3 2=C4", "Keypad")
    p, w = lcd()
    C["lcd"] = dict(parts=p, wires=w, schematic=["UNO", lcd_links(), "LCD1602"])
    p, w = lcd()
    p.update({"thermistor": ("ntc", 330, 470), "10_kΩ_resistor": ("r10k", 160, 500)})
    C["thermometer"] = dict(parts=p, wires=w + ["plus.b1 > thermistor.2", "thermistor.1 > 10_kΩ_resistor.2", "uno.A0 > thermistor.1" , "ground.b2 > 10_kΩ_resistor.1"],
        schematic=["UNO", lcd_links() + [("A0", ["div:NTC:thermistor|R:10 kΩ"], "@")], "LCD1602"])
    p, w, s = eight_lights(); C["shift"] = dict(parts=p, wires=w, schematic=s)
    C["serial-lights"] = C["shift"]
    p, w, s = eight_lights()
    p.update({"photoresistor": ("ldr", 300, 470), "1_kΩ_resistor": ("r1k", 110, 500)})
    C["photocell"] = dict(parts=p, wires=w + ["plus.b1 > photoresistor.2", "photoresistor.1 > 1_kΩ_resistor.2", "uno.A0 > photoresistor.1", "ground.b1 > 1_kΩ_resistor.1"],
        schematic=["UNO", s[1] + [("A0", ["div:LDR:photoresistor|R:1 kΩ"], "@")], *s[2:]])
    seg = "A B C D E F G DP".split()
    base = {"uno": UNO, "plus": ("rail+8", 560, -130), "chip": ("74hc595", 600, 20)}
    p = dict(base, ground=("rail-16", 560, 740), digit=("seg1", 800, 460))
    w = ["uno.8 > chip.DS", "uno.10 > chip.SHCP", "uno.9 > chip.STCP", "uno.5V > plus.t1", "uno.GND.3 > ground.t1", "plus.b3 > chip.VCC", "plus.b7 > chip.MR", "ground.t16 > chip.OE", "ground.t15 > chip.GND"]
    for k, n in enumerate(seg): p[f"resistor_{n}"] = ("r220", 580 + k * 72, 260, 90)
    w += [f"chip.Q{k} > resistor_{n}.1" for k, n in enumerate(seg)] + [f"resistor_{n}.2 > digit.{n}" for n in seg] + ["digit.COM.1 > ground.t8"]
    C["seven-segment"] = dict(parts=p, wires=w, schematic=["UNO", links595("8", "10", "9"), "74HC595", [(f"Q{k}", ["R:220 Ω"], n) for k, n in enumerate(seg)] + [(G, [], "common")], "1-digit\ndisplay"])
    p = dict(base, ground=("rail-16", 560, 620), display=("seg4", 640, 300))
    w = w[:9] + [f"chip.Q{k} > display.{n}" for k, n in enumerate(seg)]
    for k in range(4): p[f"resistor_{k+1}"] = ("r220", 1010, 300 + 50 * k)
    w += [f"display.DIG{k+1} > resistor_{k+1}.1" for k in range(4)] + [f"resistor_{k+1}.2 > ground.t{16-k if k else 14}" for k in range(4)]
    w = [x.replace("ground.t16 > chip.OE", "ground.t12 > chip.OE").replace("ground.t15 > chip.GND", "ground.t11 > chip.GND") for x in w]
    C["four-digits"] = dict(parts=p, wires=w, schematic=["UNO", links595("8", "10", "9"), "74HC595", [(f"Q{k}", [], n) for k, n in enumerate(seg)], "4-digit\ndisplay", [(f"DIG{k+1}", ["R:220 Ω"], G) for k in range(4)], ""])
    drive = [("5", [], "EN1"), ("4", [], "IN1"), ("3", [], "IN2"), (V, [], "VS (motor power)"), (V, [], "VSS (chip power)"), (G, [], "GND")]
    p = {"uno": UNO, "chip": ("l293d", 560, 40), "motor": ("motor", 620, 270), "power": ("power", 1040, 330), "plus": ("rail+8", 560, -130), "ground": ("rail-8", 560, 500)}
    w = ["power.5V > plus.t8", "power.GND > ground.t8", "uno.GND.3 > ground.t1", "plus.b1 > chip.VSS", "plus.b8 > chip.VS", "ground.t6 > chip.GND#1",
         "uno.5 > chip.EN1", "uno.4 > chip.IN1", "uno.3 > chip.IN2", "chip.OUT1 > motor.1", "chip.OUT2 > motor.2"]
    C["motor"] = dict(parts=p, wires=w, schematic=["UNO", drive + [("GND", [], G)], "L293D", [("OUT1", [], "+"), ("OUT2", [], "−")], "Motor"])
    p = {"uno": UNO, "chip": ("l293d", 560, 40), "relay": ("relay", 640, 250), "motor": ("motor", 560, 440), "power": ("power", 1040, 330), "plus": ("rail+8", 560, -130), "ground": ("rail-8", 560, 660)}
    w = w[:9] + ["chip.OUT1 > relay.coil 1", "chip.OUT2 > relay.coil 2", "plus.b7 > relay.COM", "relay.NO > motor.1", "motor.2 > ground.t4"]
    C["relay"] = dict(parts=p, wires=w, schematic=["UNO", drive + [("GND", [], G)], "L293D", [("OUT1", [], "coil 1"), ("OUT2", [], "coil 2")], "Relay", [("COM", [], V), ("NO", ["M:motor"], G)], ""])
    step = [("11", [], "IN1"), ("10", [], "IN2"), ("9", [], "IN3"), ("8", [], "IN4")]
    p = {"uno": UNO, "driver": ("uln2003", 560, 30), "stepper": ("stepper", 900, 50), "power": ("power", 560, 300)}
    w = ["uno.11 > driver.IN1", "uno.10 > driver.IN2", "uno.9 > driver.IN3", "uno.8 > driver.IN4", "power.5V > driver.+", "power.GND > driver.−", "uno.GND.3 > power.GND", "driver.motor > stepper.plug"]
    C["stepper"] = dict(parts=p, wires=w, schematic=["UNO", step + [("GND", [], "−"), ("@+5V module", [], "+")], "ULN2003\ndriver", [("motor", [], "plug")], "Stepper\nmotor"])
    p = dict(p, **{"infrared_receiver": ("ir", 180, -330), "remote": ("remote", 20, -400)})
    C["remote-stepper"] = dict(parts=p, wires=["uno.12 > infrared_receiver.signal", "uno.5V > infrared_receiver.VCC", "uno.GND.1 > infrared_receiver.GND"] + w,
        schematic=["UNO", step + [("GND", [], "−"), ("@+5V module", [], "+")], "ULN2003\ndriver", [("motor", [], "plug")], "Stepper\nmotor"],
        second=["UNO", [("12", [], "signal"), ("5V", [], "+"), ("GND", [], "−")], "Infrared\nreceiver"])
    C["matrix"] = module("lights", "matrix", 560, 60, "5V=VCC GND.3=GND 12=DIN 11=CS 10=CLK", "64 lights\nMAX7219")
    C["clock"] = module("clock", "rtc", 600, 180, "GND.3=GND 5V=VCC A4=SDA A5=SCL", "Clock\nDS1307")
    C["infrared"] = module("receiver", "ir", 300, -290, "2=signal 5V=VCC GND.1=GND", "Infrared\nreceiver", more={"remote": ("remote", 480, -330)})
    C["gyro"] = module("motion_sensor", "mpu", 560, 400, "5V=VCC GND.3=GND A5=SCL A4=SDA", "Motion sensor\nMPU-6500")
    C["rfid"] = module("card_reader", "rc522", 600, -30, "3.3V=3.3V 9=RST GND.3=GND 12=MISO 11=MOSI 13=SCK 10=SDA", "Card reader\nRC522")
    C["part-meter"] = dict(parts={"uno": UNO, "known_resistor": ("r10k", 520, 420), "mystery_part": ("rx", 700, 420)},
        wires=["uno.5V > known_resistor.1", "known_resistor.2 > mystery_part.1", "uno.A0 > mystery_part.1", "mystery_part.2 > uno.GND.3"],
        schematic=["UNO", [("A0", ["div:R:known, 10 kΩ|R:mystery part"], "@"), ("GND", [], G)], ""])
    C["two-thermometers"] = dict(parts={"uno": UNO, "thermistor": ("ntc", 640, 420), "10_kΩ_resistor": ("r10k", 470, 450), "weather_sensor": ("dht", 600, 60), "plus": ("rail+4", 480, 250), "ground": ("rail-4", 480, 340)},
        wires=["uno.5V > plus.t1", "uno.GND.3 > ground.b1", "uno.2 > weather_sensor.data", "plus.t2 > weather_sensor.+", "ground.t3 > weather_sensor.−", "plus.b4 > thermistor.2", "thermistor.1 > 10_kΩ_resistor.2", "uno.A0 > thermistor.1", "ground.b2 > 10_kΩ_resistor.1"],
        schematic=["UNO", [("2", [], "data"), (V, [], "+"), (G, [], "−"), ("A0", ["div:NTC:thermistor|R:10 kΩ"], "@"), ("GND", [], G)], "DHT11"])
    C["sound-ruler"] = dict(parts={"uno": UNO, "distance_sensor": ("sonar", 60, -290), "weather_sensor": ("dht", 600, 20), "plus": ("rail+4", 560, 250), "ground": ("rail-4", 560, 330)},
        wires=["uno.5V > plus.t1", "uno.GND.3 > ground.b1", "uno.11 > distance_sensor.TRIG", "uno.12 > distance_sensor.ECHO", "plus.t4 > distance_sensor.VCC", "uno.GND.1 > distance_sensor.GND", "uno.2 > weather_sensor.data", "plus.t2 > weather_sensor.+", "ground.t3 > weather_sensor.−"],
        schematic=["UNO", [("11", [], "Trig"), ("12", [], "Echo"), (V, [], "VCC"), (G, [], "GND")], "Distance sensor\nHC-SR04"], second=["UNO", [("2", [], "data"), ("5V", [], "+"), ("GND", [], "−")], "DHT11"])
    C["thinking-fan"] = dict(parts=None, wires=[], schematic=["Thermometer", [("temperature", [], "measures")], "UNO\ndecides", [("speed", [], "in")], "L293D\npower", [("out", [], "turns")], "Fan"])
    C["steady-hand"] = dict(parts={"uno": UNO, "servo": ("servo", 560, -60), "motion_sensor": ("mpu", 200, 450), "power": ("power", 900, 260), "plus": ("rail+5", 560, 250), "ground": ("rail-5", 560, 360)},
        wires=["power.5V > plus.t5", "power.GND > ground.t5", "uno.GND.3 > ground.t1", "uno.9 > servo.signal", "plus.t2 > servo.5V", "ground.t2 > servo.GND", "uno.5V > motion_sensor.VCC", "uno.GND.2 > motion_sensor.GND", "uno.A4 > motion_sensor.SDA", "uno.A5 > motion_sensor.SCL"],
        schematic=["UNO", [("9", [], "signal"), ("@+5V module", [], "+"), ("GND", [], "−")], "Servo\nSG90"], second=["UNO", [("A4", [], "SDA"), ("A5", [], "SCL"), ("5V", [], "VCC"), ("GND", [], "GND")], "Motion sensor\nMPU-6500"])
    # Ideas inspired by builds around the world
    p = {"uno": UNO, "buzzer": ("buzzer", -190, -20), "ground": ("rail-16", 520, 60), "button_ground": ("rail-8x86.4", -120, -120)}
    w = ["uno.GND.3 > ground.b1", "uno.GND.1 > button_ground.b5"]; lights, keys = [], []
    for k, (c, led, btn) in enumerate((("red", 2, 9), ("yellow", 3, 10), ("blue", 4, 11), ("green", 5, 12))):
        p[f"{c}_resistor"] = ("r220", 560 + k * 170, -240, 90); p[f"{c}_LED"] = (f"led-{c}", 531 + k * 170, -110)
        p[f"{c}_button"] = ("button", 320 - k * 160, -260)
        w += [f"uno.{led} > {c}_resistor.1", f"{c}_resistor.2 > {c}_LED.A", f"{c}_LED.C > ground.t{1 + 4 * k}"]
        lights.append((str(led), ["R:220 Ω", f"LED:{c}"], G)); keys.append((str(btn), [f"SW:{c} button"], G))
    for k, (c, btn) in enumerate((("red", 9), ("yellow", 10), ("blue", 11), ("green", 12))):
        w += [f"uno.{btn} > {c}_button.2.r", f"{c}_button.1.l > button_ground.t{(6, 4, 2, 1)[k]}"]
    w += ["uno.8 > buzzer.+", "uno.GND.2 > buzzer.-"]
    C["memory-game"] = dict(parts=p, wires=w, schematic=["UNO", lights + keys + [("8", ["BUZ:passive buzzer"], G), ("GND", [], G)], ""])
    sonar = ["uno.11 > distance_sensor.TRIG", "uno.12 > distance_sensor.ECHO"]
    echo = ["UNO", [("11", [], "Trig"), ("12", [], "Echo"), ("5V", [], "VCC"), ("GND", [], "GND")], "Distance sensor\nHC-SR04"]
    turn = ["UNO", [("9", [], "signal"), ("5V", [], "+"), ("GND", [], "−")], "Servo\nSG90"]
    C["too-close"] = dict(parts={"uno": UNO, "distance_sensor": ("sonar", 60, -290), "resistor": ("r220", 520, -110), "LED": ("led-red", 660, -190), "buzzer": ("buzzer", 560, 60), "ground": ("rail-6", 540, 260)},
        wires=["uno.5V > distance_sensor.VCC", *sonar, "uno.GND.1 > distance_sensor.GND", "uno.GND.3 > ground.t1", "uno.6 > resistor.1", "resistor.2 > LED.A", "LED.C > ground.t6", "uno.8 > buzzer.+", "buzzer.- > ground.t2"],
        schematic=echo, second=["UNO", [("6", ["R:220 Ω", "LED:red"], G), ("8", ["BUZ:active buzzer"], G), ("GND", [], G)], ""])
    C["air-theremin"] = dict(parts={"uno": UNO, "distance_sensor": ("sonar", 60, -290), "buzzer": ("buzzer", 560, 0)},
        wires=["uno.5V > distance_sensor.VCC", *sonar, "uno.GND.1 > distance_sensor.GND", "uno.8 > buzzer.+", "uno.GND.3 > buzzer.-"],
        schematic=echo, second=["UNO", [("8", ["BUZ:passive buzzer"], G), ("GND", [], G)], ""])
    d = C["seven-segment"]
    C["dice"] = dict(parts=dict(d["parts"], tilt_switch=("tilt", 120, -190)), wires=["uno.2 > tilt_switch.2", "uno.GND.1 > tilt_switch.1", *d["wires"]], schematic=d["schematic"],
        second=["UNO", [("2", ["TILT:tilt switch"], G), ("GND", [], G)], ""])
    p, w = lcd()
    p.update({"button": ("button", 40, -190), "resistor": ("r220", 230, -330), "LED": ("led-red", 380, -440)})
    C["reaction"] = dict(parts=p, wires=w + ["uno.2 > button.2.r", "button.1.l > uno.GND.1", "uno.6 > resistor.1", "resistor.2 > LED.A", "LED.C > ground.b4"],
        schematic=["UNO", lcd_links(), "LCD1602"], second=["UNO", [("2", ["SW:button"], G), ("6", ["R:220 Ω", "LED:red"], G), ("GND", [], G)], ""])
    C["radar"] = dict(parts={"computer": ("laptop", -420, 0), "uno": UNO, "distance_sensor": ("sonar", 60, -290), "servo": ("servo", 560, -80), "plus": ("rail+4", 540, 200), "ground": ("rail-4", 540, 290)},
        wires=["computer.USB > uno.USB", "uno.5V > plus.t1", "uno.GND.3 > ground.t1", *sonar, "plus.t4 > distance_sensor.VCC", "uno.GND.1 > distance_sensor.GND", "uno.9 > servo.signal", "plus.t2 > servo.5V", "ground.t2 > servo.GND"],
        schematic=echo, second=turn)
    C["light-follower"] = dict(parts={"uno": UNO, "servo": ("servo", 600, -60), "left_photoresistor": ("ldr", 330, 480), "left_10_kΩ_resistor": ("r10k", 130, 510), "right_photoresistor": ("ldr", 760, 480), "right_10_kΩ_resistor": ("r10k", 560, 510), "plus": ("rail+6", 560, 250), "ground": ("rail-6", 560, 340)},
        wires=["uno.5V > plus.t1", "uno.GND.3 > ground.b1", "uno.9 > servo.signal", "plus.t2 > servo.5V", "ground.t2 > servo.GND",
               "plus.b1 > left_photoresistor.2", "left_photoresistor.1 > left_10_kΩ_resistor.2", "uno.A0 > left_photoresistor.1", "ground.b2 > left_10_kΩ_resistor.1",
               "plus.b6 > right_photoresistor.2", "right_photoresistor.1 > right_10_kΩ_resistor.2", "uno.A1 > right_photoresistor.1", "ground.b3 > right_10_kΩ_resistor.1"],
        schematic=["UNO", [("A0", ["div:LDR:left|R:10 kΩ"], "@"), ("A1", ["div:LDR:right|R:10 kΩ"], "@")], ""], second=turn)
    C["lock"] = dict(parts={"uno": UNO, "dial": ("encoder", 600, -260), "servo": ("servo", 600, 0), "buzzer": ("buzzer", 170, -250), "plus": ("rail+4", 560, 250), "ground": ("rail-4", 560, 340)},
        wires=["uno.5V > plus.t1", "uno.GND.3 > ground.t1", "uno.2 > dial.CLK", "uno.3 > dial.DT", "uno.4 > dial.SW", "plus.t2 > dial.+", "ground.t2 > dial.GND", "uno.9 > servo.signal", "plus.t4 > servo.5V", "ground.t4 > servo.GND", "uno.8 > buzzer.+", "uno.GND.1 > buzzer.-"],
        schematic=["UNO", [("2", [], "CLK"), ("3", [], "DT"), ("4", [], "SW"), ("5V", [], "+"), ("GND", [], "GND")], "Rotary\nencoder"], second=turn, third=["UNO", [("8", ["BUZ:passive buzzer"], G), ("GND", [], G)], ""])
    show = ["uno.12 > lights.DIN", "uno.11 > lights.CS", "uno.10 > lights.CLK", "plus.t3 > lights.VCC", "ground.t3 > lights.GND"]
    look = ["UNO", [("12", [], "DIN"), ("11", [], "CS"), ("10", [], "CLK"), ("5V", [], "VCC"), ("GND", [], "GND")], "64 lights\nMAX7219"]
    both = {"uno": UNO, "lights": ("matrix", 620, -60), "plus": ("rail+4", 560, 180), "ground": ("rail-4", 560, 260)}
    C["pong"] = dict(parts=dict(both, joystick=("joystick", 640, 360)), wires=["uno.5V > plus.t1", "uno.GND.3 > ground.t1", *show, "plus.b4 > joystick.+5V", "ground.b2 > joystick.GND", "uno.A0 > joystick.VRx"],
        schematic=look, second=["UNO", [("A0", [], "VRx"), ("5V", [], "+5V"), ("GND", [], "GND")], "Joystick"])
    C["hourglass"] = dict(parts=dict(both, motion_sensor=("mpu", 640, 420)), wires=["uno.5V > plus.t1", "uno.GND.3 > ground.t1", *show, "plus.b4 > motion_sensor.VCC", "ground.b2 > motion_sensor.GND", "uno.A4 > motion_sensor.SDA", "uno.A5 > motion_sensor.SCL"],
        schematic=look, second=["UNO", [("A4", [], "SDA"), ("A5", [], "SCL"), ("5V", [], "VCC"), ("GND", [], "GND")], "Motion sensor\nMPU-6500"])
    C["led-sensor"] = dict(parts={"uno": UNO, "resistor": ("r220", 420, -130), "LED": ("led-red", 570, -210)}, wires=["uno.3 > resistor.1", "resistor.2 > LED.A", "LED.C > uno.2"],
        schematic=["UNO\npin 3 side", [("3", ["R:220 Ω", "LED:red"], "2")], "UNO\npin 2 side"])
    C["ball-beam"] = dict(parts={"uno": UNO, "distance_sensor": ("sonar", 60, -290), "servo": ("servo", 600, -80), "power": ("power", 940, 220), "plus": ("rail+5", 560, 220), "ground": ("rail-5", 560, 320)},
        wires=["power.5V > plus.t5", "power.GND > ground.t5", "uno.GND.3 > ground.t1", "uno.9 > servo.signal", "plus.t2 > servo.5V", "ground.t2 > servo.GND", "uno.5V > distance_sensor.VCC", *sonar, "uno.GND.1 > distance_sensor.GND"],
        schematic=echo, second=["UNO", [("9", [], "signal"), ("@+5V module", [], "+"), ("GND", [], "−")], "Servo\nSG90"])
    return C
