// Rocky's numbers, in one place. Wiring, geometry from the CAD, joint limits, gaits and safety.
// Most settings that change on the bench (calibration, frame rate, receiver reversing) live in flash
// and are set from the console instead (type h).
#pragma once
#include <stdint.h>

// ------------------------------------------------------------------ wiring (ESP32-S3 GPIO numbers)
#define PIN_SDA       8     // I2C to both PCA9685s (as in the bench sketch)
#define PIN_SCL       9
#define PIN_CAL       4     // clock calibration only: a jumper from a PCA9685's channel 15 PWM pin
#define PIN_ONEWIRE  18     // DS18B20 data, 4.7 kOhm pull-up to 3V3
#define PIN_VBAT     10     // battery divider (ADC1): 4.7 kOhm from battery +, 1 kOhm to GND
#define PIN_LED      48     // the board's RGB LED (DevKitC-1 v1.0: 48, v1.1: 38); -1 for none
static const int PIN_RC[6] = {5, 6, 7, 15, 16, 17};   // receiver CH1..CH6

// ------------------------------------------------------------------ servo boards
// Board 0 (0x40) sits at the front of the deck, board 1 (0x41, A0 bridged) at the rear.
// Legs: LF, LM, LR, RF, RM, RR. Joints: coxa, femur, tibia. Channel 15 stays free on both boards
// for the clock calibration.
static const uint8_t PCA_ADDR[2] = {0x40, 0x41};
static const uint8_t SERVO_BOARD[6] = {0, 0, 1, 0, 1, 1};
static const uint8_t SERVO_CH[6][3] = {
  {0, 1, 2},     // LF  -> front board
  {8, 9, 10},    // LM  -> front board
  {0, 1, 2},     // LR  -> rear board
  {4, 5, 6},     // RF  -> front board
  {8, 9, 10},    // RM  -> rear board
  {4, 5, 6},     // RR  -> rear board
};
#define US_MIN        500.0f   // no pulse outside this is ever sent
#define US_MAX       2500.0f
#define STAGGER_TICKS 200      // each channel's pulse starts this much after the last (bench sketch)

// ------------------------------------------------------------------ geometry (hexapod CAD, mm)
// Body frame: origin at the body centre on the coxa horn-face plane, +x forward, +y left, +z up.
#define COXA_LEN     45.0f
#define FEMUR_LEN    80.0f
#define TIBIA_LEN   140.0f
#define FEMUR_DROP   15.0f     // femur axis below the coxa horn face
static const float MOUNT[6][3] = {   // coxa axis x, y and the leg's outward angle (deg)
  {60, 45, 45}, {0, 65, 90}, {-60, 45, 135}, {60, -45, -45}, {0, -65, -90}, {-60, -45, -135}};
#define REACH       115.0f     // foot from the coxa axis at rest (femur 30, tibia -119.7 at 100 mm)
#define HEIGHT_STAND 100.0f    // femur axis above the ground
#define HEIGHT_MIN   80.0f     // walking range; below ~70 the battery touches the floor
#define HEIGHT_MAX  125.0f
#define HEIGHT_REST  56.0f     // sitting: the body on the battery, the feet just off the floor
#define HEIGHT_RATE  30.0f     // mm/s when the height changes while standing

// The pose the horns go on at (servo at 1500 us): the standing pose.
static const float FIT_ANGLE[3] = {0.0f, 30.0f, -119.7f};
// +1 when the CAD's + direction is clockwise seen from the horn (femur, tibia), -1 when it is
// counter-clockwise (coxa: its horn faces up, + swings the leg counter-clockwise from above).
static const int JOINT_DIR[3] = {-1, +1, +1};

// ------------------------------------------------------------------ joint limits (deg, CAD convention)
// coxa: + swings the leg counter-clockwise seen from above. femur: + raises the knee, 0 = level.
// tibia: relative to the femur, 0 = straight on, -120 = the standing claw.
#define COXA_MIN    -34.0f     // design range +-35
#define COXA_MAX     34.0f
#define FEMUR_MIN   -20.0f
#define FEMUR_MAX    96.0f     // the CAD-checked wave pose is 95
#define FEMUR_MAX_SIDE 88.0f   // ...falling to this at |coxa| >= 30 (the knee nears the shell)
#define TIBIA_MAX   -80.0f
#define TIBIA_MIN   -147.0f    // fully folded; needs the femur at +15 or more
#define TIBIA_MIN_LOW -140.0f  // ...with the femur at +10 or lower (the shin meets its own coxa link)
#define NEIGHBOUR_MAX 36.0f    // two side neighbours may close by at most this much in total (they touch at 45)

// ------------------------------------------------------------------ gaits
#define STEP_HEIGHT  30.0f     // swing lift, mm
#define STRIDE_MAX   50.0f     // a foot's full stride, mm (the CAD-checked tripod extremes, +-12.4 deg)
#define ACCEL        250.0f    // mm/s^2: how fast the walking speed may change
#define YAW_ACCEL    60.0f     // deg/s^2
// Cycle frequencies (Hz). Ripple keeps four feet down; tripod three; wave five.
#define HZ_WAVE      0.45f
#define HZ_RIPPLE    1.0f
#define HZ_TRIPOD    1.2f
#define HZ_TRIPOD_FAST 1.6f    // walk in bursts: about 0.8 of a femur's stall

// ------------------------------------------------------------------ receiver (FlySky FS-R6B, mode 2)
// CH1 right stick X: strafe   CH2 right stick Y: forward   CH3 left stick Y (throttle): height
// CH4 left stick X: turn      CH5 switch or knob: stand / sit   CH6 knob: gait and show mode
#define RC_LOST_MS   250       // no pulses this long: the link is lost
#define RC_DEADBAND   40       // us around the centre
#define RC_SIT_DELAY_S 1.5f    // link lost while standing: stop at once, sit after this

// ------------------------------------------------------------------ safety
#define TEMP_WARN    45.0f     // deg C on the servo cases (PLA brackets)
#define TEMP_SIT     50.0f     // sit down and refuse to stand...
#define TEMP_RESUME  45.0f     // ...until every sensor is below this
#define VBAT_RATIO   5.7f      // (4.7k + 1k) / 1k; fine-tuned from the console (vbat 11.62)
#define VBAT_WARN    10.8f     // 3S pack, volts, averaged over ~2 s
#define VBAT_SIT     10.3f
#define VBAT_STAND   10.6f     // won't stand up below this
#define VBAT_RESUME  11.0f     // after a low-battery sit: stays down until the pack reads this (charged or swapped)
#define IDLE_SIT_S   40.0f     // standing with no input this long: sit (0 = never). Standing heats the servos as much as walking
#define BUDGET_S     60.0f     // with no temperature sensors: at most this much standing or walking...
#define BUDGET_LEAK  0.2f      // ...earned back at this rate while sitting (60 s per 5 min)

// ------------------------------------------------------------------ Wi-Fi (laptop link, UDP console)
#define WIFI_AP_SSID "Rocky"
#define WIFI_AP_PASS "rocky-natlabs"   // 8+ characters; change it
#define WIFI_STA_SSID ""               // set these to join a network (a phone hotspot) instead of the AP
#define WIFI_STA_PASS ""
#define UDP_PORT     4210
