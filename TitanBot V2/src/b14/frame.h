#pragma once
#include <stddef.h>
#include <stdint.h>

// The first DMA timestamp and esp_timer use microseconds since boot. Reject
// old, repeated or corrupted captures before letting HTTP hold the buffer.
namespace b14 {
constexpr uint32_t maxAgeUs = 150000;
constexpr size_t maxBytes = 4608;
constexpr int initialQuality = 24;

// On the OV2640 a larger setting increases compression. Drop oversize
// frames. Recover detail slowly when there is sustained room below the cap.
struct Compression {
    int quality = initialQuality;
    int small = 0;
    bool adjust(size_t bytes) {
        if (bytes > maxBytes) {
            small = 0;
            if (quality >= 50) return false;
            quality += 2;
            return true;
        }
        if (bytes >= 3000 || quality <= initialQuality) small = 0;
        else if (++small == 16) {
            small = 0;
            quality -= 2;
            return true;
        }
        return false;
    }
};
struct Gate {
    int64_t previous = 0;
    bool accept(const uint8_t *data, size_t size, unsigned width, unsigned height,
                int64_t captured, int64_t now) {
        if (!data || size < 4 || size > maxBytes || width != 320 || height != 240 ||
            data[0] != 0xff || data[1] != 0xd8 ||
            data[size-2] != 0xff || data[size-1] != 0xd9 ||
            captured <= previous || captured > now || now - captured > maxAgeUs)
            return false;
        previous = captured;
        return true;
    }
};
}
