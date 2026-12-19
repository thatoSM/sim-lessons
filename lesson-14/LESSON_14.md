# Lesson 14: Microcontroller basics in the Wokwi web simulator, and how it joins ROS 2

By the end you will have run a robot "brain" program on a simulated Arduino Uno in your browser, typed commands to it, watched LEDs stand in for motors, seen a safety reflex that works with no PC, and understood how that board plugs into the ROS 2 driver from Lesson 11.
Time: about 2 hours. Cost: free. **Wokwi needs the internet** (it runs in your web browser at wokwi.com); everything else in this lesson works offline.

> **Honest note:** the sketch (`firmware/robot_fw/robot_fw.ino`) is compiled for an Arduino Uno in CI, and the PC-side code (`mcu_protocol.py`, `serial_hardware.py`) is tested against `fake_mcu.py`, a Python copy of the sketch's rules. **Nobody ran the sketch in Wokwi, and nothing was run on a real board.** I could not open Wokwi from the cloud. The part names in `wokwi/diagram.json` and the exact menu wording below are from memory of Wokwi's documentation; if something differs, search for the part by name in Wokwi's `+` menu.

## Part 1: Two computers, two jobs

| | Your PC / a Raspberry Pi (runs ROS 2) | A microcontroller (Arduino Uno, ESP32, Pi Pico) |
|---|---|---|
| Operating system | yes (Linux, Windows) | none: one program, started at power-on |
| Speed of reaction | tens of milliseconds, sometimes late | microseconds, always on time |
| Good at | maps, cameras, planning, Nav2 | reading sensors, making PWM, counting encoder ticks, **safety reflexes** |
| Programmed in | Python, C++ | C++ (Arduino "sketch") |

A real robot uses both. The microcontroller owns the motors and the sensors that must never be late; the ROS 2 computer decides where to go and sends "wheel speeds". If the PC crashes, the microcontroller must still stop the robot. That is what the *watchdog* in Lesson 11 does on the PC side, and what the sketch below does again on the board side. Two layers, because each can fail.

An Arduino sketch has two functions: `setup()` runs once, `loop()` runs forever.

## Part 2: Your first Wokwi project (blink)

1. Open `https://wokwi.com` in your browser (internet needed). Free accounts exist; running a simulation needs no payment. Saving projects and some features want a free account. Free projects are public.
2. Press **Start from scratch** (or "New project") and choose **Arduino Uno**. You see three tabs: `sketch.ino`, `diagram.json` and a drawing of an Uno with an LED.
3. Press the green **Play** button. The LED on the board blinks. Change `delay(1000)` to `delay(200)` and press Play again: it blinks faster.

You just edited a microcontroller program and "flashed" it in a second. No cables, no cost.

## Part 3: Load the robot brain

1. In the project, replace the contents of `sketch.ino` with the contents of `lesson-14/firmware/robot_fw/robot_fw.ino`.
2. Open the `diagram.json` tab and replace its contents with `lesson-14/wokwi/diagram.json`. You should see an Uno, four LEDs with resistors, and an ultrasonic distance sensor (HC-SR04).
   If the parts do not appear, delete the tab's text again and add the parts yourself with the blue `+` button: 4 LEDs, 4 resistors (220 ohm), 1 `HC-SR04`. Wire them as in this table:

| Board pin | Goes to | Meaning in the sketch |
|---|---|---|
| 9 | resistor, then green LED | left wheel speed (PWM brightness) |
| 8 | resistor, then red LED | left wheel reverse |
| 10 | resistor, then green LED | right wheel speed |
| 7 | resistor, then red LED | right wheel reverse |
| 3 | sensor `TRIG` | pulse out |
| 2 | sensor `ECHO` | pulse back |
| 5V, GND | sensor `VCC`, `GND` | power. Every LED's other leg goes to `GND`. |

3. Press **Play**. Open the **Serial Monitor** (the panel under the drawing). Type `V` and press Enter. Expected reply: `V robot_fw 1`.

## Part 4: Talk to it

The board speaks the text protocol in `mcu_protocol.py`. Try these in the Serial Monitor, one at a time:

| You type | Expected reply | What you see |
|---|---|---|
| `W 200 200` | `OK` | both green LEDs light at half brightness (200 of 400 mm/s) |
| `T` | `T 7 7` (numbers grow with time) | the pretend encoder ticks |
| `D` | `D 200` (cm) | the sensor reading |
| `W 200 -200` | `OK` | left green and right **red** LED: turning on the spot |
| `W 9999 9999` | `OK` | still only full brightness: the board clamps to 400 |
| `S` | `OK` | all LEDs off |
| `hello` | `E unknown` | nothing |

Now watch the **watchdog**: type `W 300 300` and then do nothing. After half a second the green LEDs go off *by themselves*. The board decided that the PC has gone quiet.

And the **obstacle reflex**: type `W 300 300`, and quickly click the HC-SR04 in the drawing and drag its distance slider to 10 cm (the board reads the sensor every 100 ms). The forward LEDs switch off. Type `W -300 -300`: reverse is still allowed (the red LEDs light). This reflex lives on the board because it must react in milliseconds even if the PC is late or gone.

Why LEDs for motors? Wokwi has no ready-made DC motor driver that I could confirm, and an LED is the simplest thing that shows "how hard" a PWM pin is driving. On a real board you would add an L298N motor driver (Lesson 11's parts list) on the same pins.

## Part 5: Read the sketch

`firmware/robot_fw/robot_fw.ino`, about 110 lines:

1. Constants at the top: pins, `MAX_MM_S`, `WATCHDOG_MS`, `STOP_CM`. The same numbers are in `mcu_protocol.py`; a test checks they match.
2. `handleLine()`: one `if` per command. Unknown input gets `E unknown`, never silence and never a crash.
3. `loop()`: read characters until a newline, measure distance every 100 ms, **safety reflexes first**, then update the pretend encoders every 20 ms.
4. Why `pulseIn(ECHO, HIGH, 30000)` has a timeout: if no echo comes back, the board must not freeze waiting forever.
5. Why line length is limited to 31 characters: a fixed buffer (`char line[32]`). A line that is too long is thrown away. A microcontroller has 2 KB of memory; running out of it crashes silently.

## Part 6: How this joins ROS 2

In Lesson 11 the driver node talks to a `Hardware` object with four methods: `set_wheel_speeds`, `read_ticks`, `stop`, `close`. There are two kinds so far: `MockHardware` (pretend) and `GpioHardware` (Raspberry Pi pins). `serial_hardware.py` is the third kind, **SerialHardware**: the same four calls become lines of text over a USB cable to the board.

```text
ROS 2 /cmd_vel  ->  robot_driver.py (Lesson 11)  ->  SerialHardware  --USB serial-->  robot_fw (the board)
                    odometry, watchdog, limits       "W 200 200"                       PWM, ticks, reflexes
/odom            <-  odometry from ticks          <-  "T 123 125"
```

Nothing above the `Hardware` line changes. You can see that without any board: run

```bash
cd ~/sim-lessons/lesson-14
python3 -m unittest discover tests
```

Expected: `Ran 17 tests ... OK`. `fake_mcu.py` is the stand-in board. One test feeds the board's ticks into Lesson 11's unchanged `DiffDriveOdometry` and checks that the robot "moved" 0.4 m after 2 seconds at 0.2 m/s.

To use it for real (later, on a PC with a board plugged in): `pip install pyserial`, then in Python `SerialHardware(open_port('COM3'))` (Windows) or `open_port('/dev/ttyUSB0')` (Linux). In `robot_driver.py` you would add one more `backend` branch next to `'mock'` and `'gpio'`. I left Lesson 11's driver unchanged on purpose: nothing here has met a real board.

**The professional way: micro-ROS.** Instead of our own text protocol, **micro-ROS** puts a small ROS 2 client *on the microcontroller* (ESP32 and Raspberry Pi Pico are supported, per the micro-ROS project) and connects it over serial or Wi-Fi to a *micro-ROS agent* on the PC, so the board appears as normal ROS 2 nodes and topics. It is the right choice for a bigger robot. We use a text protocol here because you can read it, type it, and test it without installing anything. Wokwi cannot talk to a micro-ROS agent on your PC as far as I know, so the micro-ROS step needs real hardware and is not covered.

## Part 7: Exercise

Replace the hard stop with a smooth slowdown: [EXERCISE.md](EXERCISE.md).

## Common problems

| Problem | Fix |
|---|---|
| Nothing happens when I type | Is the simulation running (Play pressed)? Does the Serial Monitor send a newline? Try typing `V` then Enter. |
| Simulation is slow or will not load | It runs on Wokwi's servers and your browser: needs internet. Offline, use `fake_mcu.py` and the tests instead. |
| LEDs never light | Check each LED's short leg goes to `GND` and that the resistor sits between the pin and the long leg. |
| Distance always `D 400` | The `HC-SR04` is not wired (TRIG to 3, ECHO to 2, 5V, GND) or the simulation is not running. |
| Compile error in Wokwi | Wokwi's compiler is stricter about pasted text: re-copy the whole file. |

## What you learned

- A microcontroller runs one program forever, reacts in microseconds, and is the right place for safety reflexes.
- A plain-text serial protocol is an easy, testable bridge to ROS 2; micro-ROS is the standard one.
- The Lesson 11 `Hardware` interface let us add a whole new kind of robot body without touching the driver.
- Test the PC side with a fake board, the board side in a simulator, and only then connect real hardware (wheels off the ground, hand on the power switch).
