// ZG-K01-FIRSTHAUL-AQUIFER-09 author-side test only: the few engine names WFBerth::Batch,
// Metal::pad and the relay functions use, so they compile and run outside the engine.
// Not engine code and not part of the game; passing here does not prove an engine build.
#pragma once
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <initializer_list>
#include <utility>
#include <vector>
using int32 = std::int32_t;
using uint8 = std::uint8_t;
#define UE_PI 3.14159265358979323846
struct FVector2D {
    double X = 0, Y = 0;
    FVector2D() = default;
    FVector2D(double x, double y) : X(x), Y(y) {}
    FVector2D operator-(const FVector2D& o) const { return {X - o.X, Y - o.Y}; }
    FVector2D operator*(double s) const { return {X * s, Y * s}; }
    FVector2D& operator+=(const FVector2D& o) { X += o.X; Y += o.Y; return *this; }
};
struct FVector {
    double X = 0, Y = 0, Z = 0;
    FVector() = default;
    FVector(double x, double y, double z) : X(x), Y(y), Z(z) {}
    static const FVector ZeroVector, XAxisVector, YAxisVector, ZAxisVector, UpVector;
    FVector operator+(const FVector& o) const { return {X + o.X, Y + o.Y, Z + o.Z}; }
    FVector operator-(const FVector& o) const { return {X - o.X, Y - o.Y, Z - o.Z}; }
    FVector operator-() const { return {-X, -Y, -Z}; }
    FVector operator*(double s) const { return {X * s, Y * s, Z * s}; }
    FVector operator/(double s) const { return {X / s, Y / s, Z / s}; }
    FVector operator^(const FVector& o) const { return {Y * o.Z - Z * o.Y, Z * o.X - X * o.Z, X * o.Y - Y * o.X}; }
    double operator|(const FVector& o) const { return X * o.X + Y * o.Y + Z * o.Z; }
    FVector& operator+=(const FVector& o) { X += o.X; Y += o.Y; Z += o.Z; return *this; }
    FVector& operator*=(double s) { X *= s; Y *= s; Z *= s; return *this; }
    double Size() const { return std::sqrt(X * X + Y * Y + Z * Z); }
    double Length() const { return Size(); }
    bool IsNearlyZero(double t = 1e-4) const { return std::fabs(X) <= t && std::fabs(Y) <= t && std::fabs(Z) <= t; }
    bool Equals(const FVector& o, double t = 1e-4) const { return std::fabs(X - o.X) <= t && std::fabs(Y - o.Y) <= t && std::fabs(Z - o.Z) <= t; }
    FVector GetSafeNormal(double t = 1e-8) const {
        const double q = X * X + Y * Y + Z * Z;
        if (q == 1.) return *this;
        if (q < t) return {};
        const double s = 1. / std::sqrt(q);
        return {X * s, Y * s, Z * s};
    }
};
inline const FVector FVector::ZeroVector{0, 0, 0}, FVector::XAxisVector{1, 0, 0}, FVector::YAxisVector{0, 1, 0},
    FVector::ZAxisVector{0, 0, 1}, FVector::UpVector{0, 0, 1};
inline FVector operator*(double s, const FVector& v) { return v * s; }
template <int N> struct TInlineAllocator {};
struct FDefaultAllocator {};
template <class T, class A = FDefaultAllocator> struct TArray {
    std::vector<T> D;
    int32 Num() const { return int32(D.size()); }
    void Add(const T& v) { D.push_back(v); }
    template <class... Q> void Emplace(Q&&... q) { D.emplace_back(std::forward<Q>(q)...); }
    void Append(std::initializer_list<T> l) { D.insert(D.end(), l.begin(), l.end()); }
    T& operator[](int32 i) { return D[size_t(i)]; }
    const T& operator[](int32 i) const { return D[size_t(i)]; }
    auto begin() const { return D.begin(); }
    auto end() const { return D.end(); }
};
struct FProcMeshTangent {
    FVector T; bool Flip;
    FProcMeshTangent(FVector t, bool f) : T(t), Flip(f) {}
};
template <class T> void Swap(T& a, T& b) { std::swap(a, b); }
struct FMath {
    static double Min(double a, double b) { return a < b ? a : b; }
    static double Max(double a, double b) { return a > b ? a : b; }
    static double Abs(double a) { return std::fabs(a); }
    static double Cos(double a) { return std::cos(a); }
    static double Sin(double a) { return std::sin(a); }
    static double Atan2(double y, double x) { return std::atan2(y, x); }
    static double Frac(double a) { return a - std::floor(a); }
    static double Lerp(double a, double b, double t) { return a + (b - a) * t; }
};
