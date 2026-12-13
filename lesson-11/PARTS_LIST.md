# Parts list: a cheap ROS 2 robot car (South Africa, ZAR)

**Nothing has been bought.** This is a shopping list to think about, not an order. Prices are rand **including VAT** unless stated, read from the retailer's product page by an automated lookup on **13 December 2026**. Prices and stock move (computer memory has been getting dearer in 2026), so check the link before you decide. "Not checked" means I could not read a price: the range is a guess, not a quote.

## Free first: do you need hardware at all?

Everything in Lessons 0 to 11 runs in simulation for R0. The driver in this lesson has a **mock backend**, so you can run the whole chain (policy, driver, odometry, safety watchdog) with no robot. Buy hardware only when you want to see the policy drive on a real floor.

## The shopping list

| Part | Pick | Price (ZAR) | Source and date | Why this one |
|---|---|---|---|---|
| Computer on the robot | Raspberry Pi 4 Model B 4GB | R2,702.50, in stock | [Communica](https://www.communica.co.za/products/raspberry-pi-4b-4gb), 13 Dec 2026 | Runs Ubuntu 24.04 (64-bit) and ROS 2 Jazzy. 4 GB is comfortable for `ros-jazzy-ros-base` plus Python and a camera. |
| (or) | Raspberry Pi 5 4GB | R2,696.06 at [RS](https://za.rs-online.com/web/p/raspberry-pi/0219253), but temporarily out of stock with new stock due about 11 Jan 2027 (page copy dated 11 Oct 2026); R3,885.00 in stock ([COMX](https://www.comx-computers.co.za/RASPBERRY4GB-Raspberry-Pi-5-4GB-Mini-PC-with-4GB-ram-Buy-p-320738.php), 13 Dec 2026) | as listed | Faster, but needs a 5 V / 5 A supply and costs the same or more. The Pi 4 is enough. |
| Chassis, motors, wheels, encoder discs | BMT 2WD acrylic chassis kit | R100.00, in stock | [Communica](https://www.communica.co.za/products/bmt-chassis-2wd-kit-acrylic), 13 Dec 2026 | Two gear motors, two wheels, a caster, two 20-slot encoder discs and a 4-cell battery box for R100. Cheapest way in. |
| (or) the same plus an Arduino and driver | Smart Robot Car chassis kit with speed encoder | R543.69, 4 in stock | [PiShop](https://www.pishop.co.za/store/avoidance-tracking-smart-robot-car-chassis-kit-speed-encoder-battery-box-2wd-ultrasonic-module-for-arduino-kit), 13 Dec 2026 | Includes an UNO and an L298N you would not need with a Pi. Only worth it if you want the Arduino for something else. |
| Motor driver | L298N dual H-bridge board | R34.99 ([Communica](https://www.communica.co.za/products/bdd-dual-motor-driver-l298-screw)) to R44.90 ([PiShop](https://www.pishop.co.za/store/generic3/l298n-dual-h-bridge-stepper-motor-driver-board), 49 in stock), 13 Dec 2026 | as listed | See "Motor driver choice" below. |
| Wheel encoders | 2 x LM393 slot speed sensor module | Not checked, about R15 to R40 each | [Communica listing](https://www.communica.co.za/products/hkd-mini-speed-sensor-lm393) (page would not load for the lookup) | Reads the slots of the encoder discs from the chassis kit. One pulse per slot, no direction. |
| Battery | 2 x 18650 Li-ion cells and a 2-cell holder | Not checked, about R150 to R350 for cells (protected, branded) plus holder and charger | check a SA retailer; do not buy unbranded "9800 mAh" cells | 7.4 V for the motors, and (through the buck converter) the Pi. The 4 x AA holder in the kit works for a first test (6 V). |
| 5 V supply for the Pi | Buck converter, 5 V and at least 3 A (Pi 4) or 5 A (Pi 5), or a USB power bank | Not checked, about R50 to R100 for a buck module; a power bank is R150 and up | Bob Shop listed an LM2596 module at R54.51 on 13 Dec 2026, but the listing was marked closed | **Do not** power the Pi from the motor battery directly. Do not share a cheap converter between motors and Pi (motor spikes reset the Pi). |
| Bench power for the Pi | Official 27 W USB-C power supply | R239.90, 363 in stock | [PiShop](https://www.pishop.co.za/store/raspberry-pi-official-27w-usb-c-power-supply-white-51v-5a-psu-type-eufor-pi5?keyword=a), 13 Dec 2026 | For setting the Pi up at your desk. Skip it if you already have a good 5 V / 3 A USB-C charger (Pi 4). |
| Memory card | microSD 32 GB, A1 or A2, a known brand | Not checked, about R100 to R200 | any large retailer | The Pi boots from it. A fake card is the most common cause of "random" Pi failures. |
| Camera (optional, Lesson 9) | Raspberry Pi Camera Module 3 | R632.47, in stock | [RS](https://za.rs-online.com/web/p/raspberry-pi-cameras/0219259), 13 Dec 2026 | Free-tier option first: a USB webcam you already own works too. Skip the camera for the driving lesson. |
| Wires, switch, heat shrink | Jumper wires, a rocker switch, a fuse | Not checked, about R50 to R100 | any electronics shop | Put a switch and a fuse (2 A) in the motor battery lead. |

## Budget

| Build | What | About |
|---|---|---|
| Simulation only | Your PC | **R0** |
| Cheapest real robot | Pi 4 (R2,703) + chassis kit (R100) + L298N (R35 to R45) + sensors, battery, buck converter, SD card, wires (about R450 to R900, mostly unchecked) | **R3,300 to R3,800** |
| Plus a camera | add the Camera Module 3 | add R632 |

The Raspberry Pi is more than three quarters of the cost. If a Pi is out of reach, the lesson still works fully in simulation, and a used Pi 4 or an old laptop riding on the chassis are the usual cheaper ways.

## Motor driver choice

**This lesson uses the L298N** (R35 to R45) because it is the cheapest, it is in stock everywhere in South Africa, and its two-direction-pins-plus-one-PWM-pin wiring is the one every tutorial shows. Its downsides are real: it wastes about 2 V as heat, so from a 7.4 V battery the 6 V TT motors only see about 5.4 V; it gets hot; and it is bulky. That is fine for a slow lesson robot.

Upgrade path: a **TB6612FNG** board (dual 1.2 A, MOSFETs, about 0.5 V drop, cooler, works with the same three pins per motor). I saw one at R232.56 on a marketplace listing that was already closed on 13 Dec 2026, so treat that as "roughly R100 to R250 when in stock", not a price. The `GpioHardware` class works unchanged with a TB6612FNG (IN1, IN2 and PWM per motor; connect STBY to 3.3 V).

## What the Pi needs to run ROS 2 Jazzy

- **Ubuntu Server 24.04, 64-bit (arm64)** written to the SD card with the Raspberry Pi Imager (it has "Ubuntu Server 24.04 LTS (64-bit)" under "Other general-purpose OS"). The Jazzy binary packages are built for Ubuntu 24.04, so Raspberry Pi OS is not the easy route. (Imager menu names change; if you cannot find it, search the list for "Ubuntu Server 24.04".)
- `ros-jazzy-ros-base` (no GUI), not `ros-jazzy-desktop`. Do not run Gazebo or RViz on the Pi; run them on your PC and connect over the same Wi-Fi with the same `ROS_DOMAIN_ID`.
- 4 GB RAM is comfortable, 2 GB is tight. A fan or heatsink for the Pi 4.
- For the GPIO: `sudo apt install python3-gpiozero python3-lgpio` (the Pi 5 needs `lgpio`).

## Wiring (Pi 4, BCM numbers, matches `driver/pins_pi.yaml`)

| Pi (BCM) | Goes to |
|---|---|
| 17 | L298N IN1 (left direction A) |
| 27 | L298N IN2 (left direction B) |
| 12 | L298N ENA (left speed, PWM). **Remove the jumper cap on ENA.** |
| 22 | L298N IN3 (right direction A) |
| 23 | L298N IN4 (right direction B) |
| 13 | L298N ENB (right speed, PWM). **Remove the jumper cap on ENB.** |
| 5 | left LM393 module OUT |
| 6 | right LM393 module OUT |
| 3.3 V | both LM393 modules VCC |
| GND | L298N GND, both LM393 GND, **and the battery minus** (all grounds joined) |

Motor battery plus goes through the switch and fuse to the L298N 12 V terminal; the L298N OUT1/OUT2 go to the left motor and OUT3/OUT4 to the right. If a wheel turns the wrong way, swap that motor's two wires.
