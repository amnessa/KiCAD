// Turns gyroscope + accelerometer readings into rotation angles.
//
// The gyroscope tells how fast we rotate. Adding that up over time gives an angle, but small
// errors add up too, so the angle slowly drifts. The accelerometer feels gravity, so it always
// knows where "up" is, but it is noisy and disturbed by movement. Orientation uses the gyroscope
// for fast movement and gently pulls the result towards the accelerometer's "up".
//
// Gravity can't correct a rotation around the vertical line, so that one direction still drifts.
#pragma once

#include <math.h>

struct Vec {
  float x, y, z;
};

// Quaternion: one rotation in space, stored as four numbers. Unlike three separate angles it has
// no positions where it breaks down.
struct Quat {
  float w, x, y, z;
};

inline Quat multiply(const Quat &a, const Quat &b) {
  return {a.w * b.w - a.x * b.x - a.y * b.y - a.z * b.z,
          a.w * b.x + a.x * b.w + a.y * b.z - a.z * b.y,
          a.w * b.y - a.x * b.z + a.y * b.w + a.z * b.x,
          a.w * b.z + a.x * b.y - a.y * b.x + a.z * b.w};
}

inline Quat normalized(const Quat &q) {
  float n = sqrtf(q.w * q.w + q.x * q.x + q.y * q.y + q.z * q.z);
  return {q.w / n, q.x / n, q.y / n, q.z / n};
}

class Orientation {
public:
  // Start from the measured direction of gravity. accel is in g.
  void begin(const Vec &accel) {
    float n = length(accel);
    if (n < 0.1f) return;
    if (accel.z / n < -0.9999f) {
      q = {0, 1, 0, 0};  // exactly upside down
    } else {
      q = normalized({1 + accel.z / n, accel.y / n, -accel.x / n, 0});
    }
    setZero();
  }

  // Call for every new sample. gyro in degrees per second, accel in g, dt in seconds.
  void update(const Vec &gyro, const Vec &accel, float dt) {
    const float toRad = float(M_PI) / 180;
    Vec w = {gyro.x * toRad, gyro.y * toRad, gyro.z * toRad};

    // Trust the accelerometer only when it feels about 1 g, so not while being shaken. The limit
    // is wide because an uncalibrated sensor can be off by several percent.
    float n = length(accel);
    if (fabsf(n - 1) < 0.2f) {
      Vec a = {accel.x / n, accel.y / n, accel.z / n};
      Vec up = {2 * (q.x * q.z - q.w * q.y),  // where we currently think "up" is
                2 * (q.w * q.x + q.y * q.z),
                q.w * q.w - q.x * q.x - q.y * q.y + q.z * q.z};
      w.x += GRAVITY_PULL * (a.y * up.z - a.z * up.y);
      w.y += GRAVITY_PULL * (a.z * up.x - a.x * up.z);
      w.z += GRAVITY_PULL * (a.x * up.y - a.y * up.x);
    }

    Quat step = {1, w.x * dt / 2, w.y * dt / 2, w.z * dt / 2};
    q = normalized(multiply(q, step));
  }

  // The current position becomes 0, 0, 0.
  void setZero() { zero = q; }

  // Rotation since setZero() around the sensor's X, Y and Z axes, in degrees (-180 to 180).
  // Turning around a single axis gives exactly that angle on that axis and 0 on the others.
  Vec angles() const {
    Quat r = multiply({zero.w, -zero.x, -zero.y, -zero.z}, q);
    if (r.w < 0) r = {-r.w, -r.x, -r.y, -r.z};  // take the short way round
    float s = sqrtf(r.x * r.x + r.y * r.y + r.z * r.z);
    if (s < 1e-6f) return {0, 0, 0};
    float k = 2 * atan2f(s, r.w) / s * 180 / float(M_PI);
    return {r.x * k, r.y * k, r.z * k};
  }

private:
  // Higher: less drift, but more noise and more disturbance by movement. 1 means it takes about
  // one second to follow gravity.
  static constexpr float GRAVITY_PULL = 1.0f;

  static float length(const Vec &v) { return sqrtf(v.x * v.x + v.y * v.y + v.z * v.z); }

  Quat q = {1, 0, 0, 0};
  Quat zero = {1, 0, 0, 0};
};
