#pragma once

namespace titan {
// DRV8833 Table 2. Values are 10-bit LEDC counts for the two input pins.
// Slow decay uses both inputs high between drive intervals. Zero coasts.
// The explicit timed braking state is handled separately in main.cpp.
struct BridgePWM { int a, b; };
constexpr BridgePWM bridgePWM(int p, bool slowDecay) {
    return p == 0 ? BridgePWM{0, 0}
        : p > 0 ? (slowDecay ? BridgePWM{1023, 1023-p} : BridgePWM{p, 0})
        : (slowDecay ? BridgePWM{1023+p, 1023} : BridgePWM{0, -p});
}
static_assert(bridgePWM(300, true).a == 1023 && bridgePWM(300, true).b == 723, "forward");
static_assert(bridgePWM(-300, true).a == 723 && bridgePWM(-300, true).b == 1023, "reverse");
static_assert(bridgePWM(300, false).a == 300 && bridgePWM(300, false).b == 0, "fast");
static_assert(bridgePWM(-300, false).a == 0 && bridgePWM(-300, false).b == 300, "fast");
static_assert(bridgePWM(0, true).a == 0 && bridgePWM(0, true).b == 0, "coast");
}  // namespace titan
