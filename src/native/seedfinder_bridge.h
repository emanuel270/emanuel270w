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

typedef struct SeedfinderMatch {
    int64_t seed;
    int32_t biome_id;
    int32_t structure_id;
    int32_t structure_x;
    int32_t structure_z;
} SeedfinderMatch;

SEEDFINDER_API int32_t seedfinder_scan(
    uint64_t first_seed,
    uint32_t seed_count,
    const char* minecraft_version,
    int32_t center_x,
    int32_t center_z,
    int32_t radius_blocks,
    int32_t biome_scale,
    const int32_t* biome_ids,
    int32_t biome_count,
    const int32_t* structure_ids,
    int32_t structure_count,
    SeedfinderMatch* output,
    uint32_t output_capacity,
    uint32_t* checked);

SEEDFINDER_API int32_t seedfinder_generate_biome_map(
    uint64_t seed,
    const char* minecraft_version,
    int32_t center_x,
    int32_t center_z,
    int32_t radius_blocks,
    int32_t resolution,
    int32_t* biome_ids);

#ifdef __cplusplus
}
#endif

#endif
