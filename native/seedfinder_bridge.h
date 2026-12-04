#ifndef SEEDFINDER_BRIDGE_H
#define SEEDFINDER_BRIDGE_H

#include <stdint.h>

#if defined(_WIN32)
#if defined(SEEDFINDER_NATIVE_BUILD)
#define SEEDFINDER_API __declspec(dllexport)
#else
#define SEEDFINDER_API __declspec(dllimport)
#endif
#else
#define SEEDFINDER_API __attribute__((visibility("default")))
#endif

#ifdef __cplusplus
extern "C" {
#endif

typedef struct SeedfinderVillageMatch {
    int64_t seed;
    int32_t village_x;
    int32_t village_z;
    int32_t reference_x;
    int32_t reference_z;
} SeedfinderVillageMatch;

/* Scans consecutive seeds; nonzero use_spawn computes the reference per seed.
 * output_capacity must be at least seed_count. Returns matches or a negative error.
 */
SEEDFINDER_API int32_t seedfinder_scan_villages(
    uint64_t first_seed,
    uint32_t seed_count,
    int32_t center_x,
    int32_t center_z,
    int32_t radius_blocks,
    int32_t use_spawn,
    uint32_t thread_count,
    SeedfinderVillageMatch* output,
    uint32_t output_capacity,
    uint32_t* checked);

#ifdef __cplusplus
}
#endif

#endif
