#!/bin/sh
# Rocky's checks on a PC (needs g++):
#   1. the pure logic (kinematics, calibration, gaits, motion): test_main.cpp
#   2. the whole firmware against simulated servo boards, receiver and sensors: firmware_sim.cpp
set -e
cd "$(dirname "$0")"
OUT="${TMPDIR:-/tmp}"
FLAGS="-std=gnu++17 -O1 -Wall -Wextra -Wno-unused-parameter"
g++ $FLAGS -o "$OUT/rocky_tests" test_main.cpp ../kin.cpp ../calib.cpp ../gait.cpp ../motion.cpp
"$OUT/rocky_tests"
g++ $FLAGS -Istubs -I.. -o "$OUT/rocky_sim" firmware_sim.cpp ../kin.cpp ../calib.cpp ../gait.cpp ../motion.cpp \
  ../servos.cpp ../rc.cpp ../net.cpp ../console.cpp -x c++ ../rocky.ino
"$OUT/rocky_sim"
