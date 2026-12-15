#include "kin.h"

#include "config.h"

const char *const LEG_NAME[NLEG] = {"LF", "LM", "LR", "RF", "RM", "RR"};
const char *const JOINT_NAME[NJOINT] = {"coxa", "femur", "tibia"};
const uint8_t PAIRS[4][2] = {{LF, LM}, {LM, LR}, {RM, RF}, {RR, RM}};

V3 homeFoot(int leg, float height, float reach) {
  float a = radf(MOUNT[leg][2]);
  return v3(MOUNT[leg][0] + reach * cosf(a), MOUNT[leg][1] + reach * sinf(a), -(FEMUR_DROP + height));
}

bool ik(int leg, V3 p, Angles &q) {
  float a = radf(MOUNT[leg][2]);
  float rx = p.x - MOUNT[leg][0], ry = p.y - MOUNT[leg][1];
  float lx = cosf(a) * rx + sinf(a) * ry;    // along the leg, outward
  float ly = -sinf(a) * rx + cosf(a) * ry;   // 90 deg counter-clockwise of it
  q[COXA] = degf(atan2f(ly, lx));
  float r = sqrtf(lx * lx + ly * ly) - COXA_LEN;
  float z = p.z + FEMUR_DROP;                // below the femur axis is negative
  float d = sqrtf(r * r + z * z);
  bool ok = true;
  const float dmin = fabsf(TIBIA_LEN - FEMUR_LEN) + 2.0f, dmax = FEMUR_LEN + TIBIA_LEN - 0.5f;
  if (d < dmin) { d = dmin; ok = false; }
  if (d > dmax) { d = dmax; ok = false; }
  float cf = clampf((FEMUR_LEN * FEMUR_LEN + d * d - TIBIA_LEN * TIBIA_LEN) / (2 * FEMUR_LEN * d), -1, 1);
  float ct = clampf((FEMUR_LEN * FEMUR_LEN + TIBIA_LEN * TIBIA_LEN - d * d) / (2 * FEMUR_LEN * TIBIA_LEN), -1, 1);
  q[FEMUR] = degf(atan2f(z, r) + acosf(cf));
  q[TIBIA] = -(180.0f - degf(acosf(ct)));
  return ok;
}

V3 fk(int leg, const Angles &q) {
  float f = radf(q[FEMUR]), t = radf(q[FEMUR] + q[TIBIA]);
  float r = COXA_LEN + FEMUR_LEN * cosf(f) + TIBIA_LEN * cosf(t);
  float z = -FEMUR_DROP + FEMUR_LEN * sinf(f) + TIBIA_LEN * sinf(t);
  float a = radf(MOUNT[leg][2] + q[COXA]);
  return v3(MOUNT[leg][0] + r * cosf(a), MOUNT[leg][1] + r * sinf(a), z);
}

// R = Rz(yaw) Ry(pitch) Rx(roll); the body sits at R * p + shift in the walking frame.
static void rot(const Pose &p, float m[3][3]) {
  float cr = cosf(radf(p.roll)), sr = sinf(radf(p.roll));
  float cp = cosf(radf(p.pitch)), sp = sinf(radf(p.pitch));
  float cy = cosf(radf(p.yaw)), sy = sinf(radf(p.yaw));
  m[0][0] = cy * cp; m[0][1] = cy * sp * sr - sy * cr; m[0][2] = cy * sp * cr + sy * sr;
  m[1][0] = sy * cp; m[1][1] = sy * sp * sr + cy * cr; m[1][2] = sy * sp * cr - cy * sr;
  m[2][0] = -sp;     m[2][1] = cp * sr;                m[2][2] = cp * cr;
}

V3 toBody(const Pose &p, V3 f) {
  float m[3][3];
  rot(p, m);
  V3 d = v3(f.x - p.x, f.y - p.y, f.z - p.z);
  return v3(m[0][0] * d.x + m[1][0] * d.y + m[2][0] * d.z,   // R transposed
            m[0][1] * d.x + m[1][1] * d.y + m[2][1] * d.z,
            m[0][2] * d.x + m[1][2] * d.y + m[2][2] * d.z);
}

V3 toWalk(const Pose &p, V3 b) {
  float m[3][3];
  rot(p, m);
  return v3(m[0][0] * b.x + m[0][1] * b.y + m[0][2] * b.z + p.x,
            m[1][0] * b.x + m[1][1] * b.y + m[1][2] * b.z + p.y,
            m[2][0] * b.x + m[2][1] * b.y + m[2][2] * b.z + p.z);
}

float liftRoom(int leg, float x, float y, float groundZ) {
  float rx = x - MOUNT[leg][0], ry = y - MOUNT[leg][1];
  float r = sqrtf(rx * rx + ry * ry) - COXA_LEN;   // from the femur axis, in plan
  const float dmin = 88.0f;                        // femur axis to foot: closer folds the tibia past about -145
  float need = r < dmin ? sqrtf(dmin * dmin - r * r) : 0;
  return fmaxf(0, -(groundZ + FEMUR_DROP) - need);
}

float femurCap(float coxa) {
  float c = fabsf(coxa);
  if (c <= 20.0f) return FEMUR_MAX;
  if (c >= 30.0f) return FEMUR_MAX_SIDE;
  return lerpf(FEMUR_MAX, FEMUR_MAX_SIDE, (c - 20.0f) / 10.0f);
}

float tibiaFloor(float femur) {
  if (femur >= 15.0f) return TIBIA_MIN;
  if (femur <= 10.0f) return TIBIA_MIN_LOW;
  return lerpf(TIBIA_MIN_LOW, TIBIA_MIN, (femur - 10.0f) / 5.0f);
}

bool jointOk(const Angles &q) {
  const float e = 0.01f;
  return q[COXA] >= COXA_MIN - e && q[COXA] <= COXA_MAX + e && q[FEMUR] >= FEMUR_MIN - e &&
         q[FEMUR] <= femurCap(q[COXA]) + e && q[TIBIA] <= TIBIA_MAX + e && q[TIBIA] >= tibiaFloor(q[FEMUR]) - e;
}

int clampJoints(Angles &q) {
  Angles o = q;
  q[COXA] = clampf(q[COXA], COXA_MIN, COXA_MAX);
  q[FEMUR] = clampf(q[FEMUR], FEMUR_MIN, femurCap(q[COXA]));
  q[TIBIA] = clampf(q[TIBIA], tibiaFloor(q[FEMUR]), TIBIA_MAX);
  int n = 0;
  for (int j = 0; j < NJOINT; j++)
    if (fabsf(q[j] - o[j]) > 0.01f) n++;
  return n;
}

int neighbourClosing(const Angles q[NLEG], float worst[1]) {
  int bad = 0;
  worst[0] = -999;
  for (const auto &pr : PAIRS) {
    float c = q[pr[0]][COXA] - q[pr[1]][COXA];
    if (c > worst[0]) worst[0] = c;
    if (c > NEIGHBOUR_MAX + 0.01f) bad++;
  }
  return bad;
}

int enforceNeighbours(Angles q[NLEG]) {
  int n = 0;
  for (int pass = 0; pass < 3; pass++) {
    bool any = false;
    for (const auto &pr : PAIRS) {
      float excess = q[pr[0]][COXA] - q[pr[1]][COXA] - NEIGHBOUR_MAX;
      if (excess <= 0) continue;
      q[pr[0]][COXA] -= excess * 0.5f + 0.01f;
      q[pr[1]][COXA] += excess * 0.5f + 0.01f;
      any = true;
      n++;
    }
    for (int l = 0; l < NLEG; l++) q[l][COXA] = clampf(q[l][COXA], COXA_MIN, COXA_MAX);
    if (!any) break;
  }
  return n;
}
