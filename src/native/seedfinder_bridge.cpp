#include <algorithm>
#include <array>
#include <cstdint>
#include <cstring>
#include <memory>
#include <vector>

#include "seedfinder_bridge.h"

#ifdef __cplusplus
#define _Thread_local thread_local
#endif
#include "finders.h"
#undef _Thread_local

namespace {

constexpr uint32_t kMaxBatchSize = 10000;
constexpr int32_t kMaxRadiusBlocks = 4096;
constexpr int32_t kMapResolutionMin = 16;
constexpr int32_t kMapResolutionMax = 256;

int parse_minecraft_version(const char* version)
{
    if (!version)
        return MC_UNDEF;
    constexpr std::array versions{
        std::pair{"1.0.0", MC_1_0},
        std::pair{"1.1.0", MC_1_1},
        std::pair{"1.2.0", MC_1_2},
        std::pair{"1.4.0", MC_1_4},
        std::pair{"1.5.0", MC_1_5},
        std::pair{"1.6.0", MC_1_6},
        std::pair{"1.7.0", MC_1_7},
        std::pair{"1.8.0", MC_1_8},
        std::pair{"1.9.0", MC_1_9},
        std::pair{"1.10.0", MC_1_10},
        std::pair{"1.11.0", MC_1_11},
        std::pair{"1.12.0", MC_1_12},
        std::pair{"1.13.0", MC_1_13},
        std::pair{"1.14.0", MC_1_14},
        std::pair{"1.16.0", MC_1_16},
        std::pair{"1.17.0", MC_1_17},
        std::pair{"1.17.30", MC_1_17_30},
        std::pair{"1.18.0", MC_1_18},
        std::pair{"1.19.0", MC_1_19},
        std::pair{"1.20.0", MC_1_20},
        std::pair{"1.21.0", MC_1_21},
        std::pair{"1.21.50", MC_1_21_50},
        std::pair{"1.21.60", MC_1_21_60},
    };
    for (const auto& [name, mc] : versions) {
        if (std::strcmp(version, name) == 0)
            return mc;
    }
    return MC_UNDEF;
}

int64_t floor_div(int64_t value, int64_t divisor)
{
    int64_t quotient = value / divisor;
    const int64_t remainder = value % divisor;
    if (remainder != 0 && ((remainder < 0) != (divisor < 0)))
        --quotient;
    return quotient;
}

int dimension_index(int dimension)
{
    if (dimension == DIM_NETHER)
        return 1;
    if (dimension == DIM_END)
        return 2;
    return 0;
}

int64_t squared_distance(int32_t x1, int32_t z1, int32_t x2, int32_t z2)
{
    const int64_t dx = static_cast<int64_t>(x1) - x2;
    const int64_t dz = static_cast<int64_t>(z1) - z2;
    return dx * dx + dz * dz;
}

int64_t signed_seed(uint64_t seed)
{
    int64_t result;
    static_assert(sizeof(result) == sizeof(seed));
    std::memcpy(&result, &seed, sizeof(result));
    return result;
}

bool matches_biome(
    const Generator* generator,
    int32_t center_x,
    int32_t center_z,
    int32_t radius,
    int32_t scale,
    const std::vector<int32_t>& targets,
    std::vector<int>& cache,
    int32_t* found_biome)
{
    if (targets.empty())
        return true;

    const int64_t min_x = floor_div(static_cast<int64_t>(center_x) - radius, scale);
    const int64_t max_x = floor_div(static_cast<int64_t>(center_x) + radius, scale);
    const int64_t min_z = floor_div(static_cast<int64_t>(center_z) - radius, scale);
    const int64_t max_z = floor_div(static_cast<int64_t>(center_z) + radius, scale);
    const int32_t width = static_cast<int32_t>(max_x - min_x + 1);
    const int32_t height = static_cast<int32_t>(max_z - min_z + 1);
    const Range range{
        scale,
        static_cast<int>(min_x),
        static_cast<int>(min_z),
        width,
        height,
        0,
        1,
    };
    if (genBiomes(generator, cache.data(), range) != 0)
        return false;

    const int64_t radius_squared = static_cast<int64_t>(radius) * radius;
    for (int32_t z = 0; z < height; ++z) {
        const int64_t block_z = (min_z + z) * scale + scale / 2;
        for (int32_t x = 0; x < width; ++x) {
            const int64_t block_x = (min_x + x) * scale + scale / 2;
            const int64_t dx = block_x - center_x;
            const int64_t dz = block_z - center_z;
            if (dx * dx + dz * dz > radius_squared)
                continue;
            const int biome = cache[static_cast<size_t>(z) * width + x];
            if (std::find(targets.begin(), targets.end(), biome) != targets.end()) {
                *found_biome = biome;
                return true;
            }
        }
    }
    return false;
}

bool find_structure(
    int32_t structure_id,
    const StructureConfig& config,
    int minecraft_version,
    uint64_t seed,
    Generator* generator,
    int32_t center_x,
    int32_t center_z,
    int32_t radius,
    Pos* found)
{
    const int64_t min_chunk_x = floor_div(
        static_cast<int64_t>(center_x) - radius, 16);
    const int64_t max_chunk_x = floor_div(
        static_cast<int64_t>(center_x) + radius, 16);
    const int64_t min_chunk_z = floor_div(
        static_cast<int64_t>(center_z) - radius, 16);
    const int64_t max_chunk_z = floor_div(
        static_cast<int64_t>(center_z) + radius, 16);
    const int64_t min_region_x = floor_div(min_chunk_x, config.regionSize);
    const int64_t max_region_x = floor_div(max_chunk_x, config.regionSize);
    const int64_t min_region_z = floor_div(min_chunk_z, config.regionSize);
    const int64_t max_region_z = floor_div(max_chunk_z, config.regionSize);
    const int64_t radius_squared = static_cast<int64_t>(radius) * radius;
    const int64_t center_region_x = floor_div(
        floor_div(center_x, 16), config.regionSize);
    const int64_t center_region_z = floor_div(
        floor_div(center_z, 16), config.regionSize);
    const int64_t max_ring = std::max({
        center_region_x - min_region_x,
        max_region_x - center_region_x,
        center_region_z - min_region_z,
        max_region_z - center_region_z,
    });
    const int64_t region_width = static_cast<int64_t>(config.regionSize) * 16;
    const auto test_region = [&](int64_t region_x, int64_t region_z) {
        if (region_x < min_region_x || region_x > max_region_x ||
            region_z < min_region_z || region_z > max_region_z)
            return false;

        const int64_t x_begin = region_x * region_width;
        const int64_t z_begin = region_z * region_width;
        const int64_t dx = center_x < x_begin ? x_begin - center_x
            : center_x >= x_begin + region_width
                ? center_x - (x_begin + region_width - 1) : 0;
        const int64_t dz = center_z < z_begin ? z_begin - center_z
            : center_z >= z_begin + region_width
                ? center_z - (z_begin + region_width - 1) : 0;
        if (dx * dx + dz * dz > radius_squared)
            return false;

        Pos candidate{};
        if (!getStructurePos(
                structure_id, minecraft_version, seed,
                static_cast<int>(region_x), static_cast<int>(region_z), &candidate))
            return false;
        if (squared_distance(candidate.x, candidate.z, center_x, center_z) >
                radius_squared ||
            !isViableStructurePos(
                structure_id, generator, candidate.x, candidate.z, 0))
            return false;
        *found = candidate;
        return true;
    };

    for (int64_t ring = 0; ring <= max_ring; ++ring) {
        if (ring == 0) {
            if (test_region(center_region_x, center_region_z))
                return true;
            continue;
        }
        for (int64_t offset = -ring; offset <= ring; ++offset) {
            if (test_region(center_region_x + offset, center_region_z - ring) ||
                test_region(center_region_x + offset, center_region_z + ring))
                return true;
        }
        for (int64_t offset = -ring + 1; offset < ring; ++offset) {
            if (test_region(center_region_x - ring, center_region_z + offset) ||
                test_region(center_region_x + ring, center_region_z + offset))
                return true;
        }
    }
    return false;
}

} // namespace

int32_t seedfinder_scan(
    uint64_t first_seed,
    uint32_t seed_count,
    const char* minecraft_version_name,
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
    uint32_t* checked)
{
    const int minecraft_version = parse_minecraft_version(minecraft_version_name);
    if (checked)
        *checked = 0;
    if (minecraft_version == MC_UNDEF || !checked || !output ||
        seed_count == 0 || seed_count > kMaxBatchSize ||
        radius_blocks < 1 || radius_blocks > kMaxRadiusBlocks ||
        biome_count < 0 || structure_count < 0 ||
        (biome_count > 0 && !biome_ids) ||
        (structure_count > 0 && !structure_ids) ||
        (biome_scale != 16 && biome_scale != 64 && biome_scale != 256)) {
        return -1;
    }
    const uint64_t required_capacity = static_cast<uint64_t>(seed_count) *
        std::max<int32_t>(1, structure_count);
    if (output_capacity < required_capacity)
        return -2;

    try {
        std::vector<int32_t> target_biomes;
        if (biome_count > 0)
            target_biomes.assign(biome_ids, biome_ids + biome_count);
        std::vector<StructureConfig> configs;
        configs.reserve(static_cast<size_t>(structure_count));
        for (int32_t index = 0; index < structure_count; ++index) {
            StructureConfig config{};
            if (!getStructureConfig(structure_ids[index], minecraft_version, &config) ||
                config.regionSize <= 0) {
                return -3;
            }
            configs.push_back(config);
        }

        bool needs_dimension[3] = {biome_count > 0, false, false};
        for (const auto& config : configs)
            needs_dimension[dimension_index(config.dim)] = true;

        std::unique_ptr<Generator> generators[3];
        constexpr int dimensions[3] = {DIM_OVERWORLD, DIM_NETHER, DIM_END};
        for (int index = 0; index < 3; ++index) {
            if (!needs_dimension[index])
                continue;
            generators[index] = std::make_unique<Generator>();
            setupGenerator(generators[index].get(), minecraft_version, 0);
        }

        int32_t biome_width = 0;
        int32_t biome_height = 0;
        std::vector<int> biome_cache;
        if (!target_biomes.empty()) {
            const int64_t min_x = floor_div(
                static_cast<int64_t>(center_x) - radius_blocks, biome_scale);
            const int64_t max_x = floor_div(
                static_cast<int64_t>(center_x) + radius_blocks, biome_scale);
            const int64_t min_z = floor_div(
                static_cast<int64_t>(center_z) - radius_blocks, biome_scale);
            const int64_t max_z = floor_div(
                static_cast<int64_t>(center_z) + radius_blocks, biome_scale);
            biome_width = static_cast<int32_t>(max_x - min_x + 1);
            biome_height = static_cast<int32_t>(max_z - min_z + 1);
            biome_cache.resize(static_cast<size_t>(biome_width) * biome_height);
        }

        uint32_t matches = 0;
        for (uint32_t offset = 0; offset < seed_count; ++offset) {
            const uint64_t seed = first_seed + offset;
            for (int index = 0; index < 3; ++index) {
                if (generators[index])
                    applySeed(generators[index].get(), dimensions[index], seed);
            }

            int32_t matched_biome = -1;
            if (!matches_biome(
                    generators[0].get(), center_x, center_z, radius_blocks,
                    biome_scale, target_biomes, biome_cache, &matched_biome))
                continue;

            std::vector<Pos> structure_positions;
            structure_positions.reserve(configs.size());
            bool all_structures_found = true;
            for (size_t index = 0; index < configs.size(); ++index) {
                const auto& config = configs[index];
                const int dimension = dimension_index(config.dim);
                Pos position{};
                if (!find_structure(
                        structure_ids[index], config, minecraft_version, seed,
                        generators[dimension].get(),
                        center_x, center_z, radius_blocks, &position)) {
                    all_structures_found = false;
                    break;
                }
                structure_positions.push_back(position);
            }
            if (!all_structures_found)
                continue;

            if (structure_positions.empty()) {
                output[matches++] = {
                    signed_seed(seed), matched_biome, -1, center_x, center_z,
                };
                continue;
            }
            for (size_t index = 0; index < structure_positions.size(); ++index) {
                output[matches++] = {
                    signed_seed(seed),
                    matched_biome,
                    structure_ids[index],
                    structure_positions[index].x,
                    structure_positions[index].z,
                };
            }
        }
        *checked = seed_count;
        return static_cast<int32_t>(matches);
    } catch (const std::exception&) {
        return -4;
    } catch (...) {
        return -5;
    }
}

int32_t seedfinder_generate_biome_map(
    uint64_t seed,
    const char* minecraft_version_name,
    int32_t center_x,
    int32_t center_z,
    int32_t radius_blocks,
    int32_t resolution,
    int32_t* biome_ids)
{
    const int minecraft_version = parse_minecraft_version(minecraft_version_name);
    if (!biome_ids || radius_blocks < 1 ||
        radius_blocks > kMaxRadiusBlocks ||
        resolution < kMapResolutionMin || resolution > kMapResolutionMax ||
        minecraft_version == MC_UNDEF)
        return -1;

    try {
        Generator generator{};
        setupGenerator(&generator, minecraft_version, 0);
        applySeed(&generator, DIM_OVERWORLD, seed);

        const int32_t radius_cells = static_cast<int32_t>(
            (static_cast<int64_t>(radius_blocks) + 3) / 4);
        const int32_t stride = std::max<int32_t>(
            1, (radius_cells * 2 + resolution - 2) / (resolution - 1));
        const int32_t origin_x = static_cast<int32_t>(
            floor_div(center_x, 4) - static_cast<int64_t>(stride) * (resolution - 1) / 2);
        const int32_t origin_z = static_cast<int32_t>(
            floor_div(center_z, 4) - static_cast<int64_t>(stride) * (resolution - 1) / 2);

        for (int32_t row = 0; row < resolution; ++row) {
            for (int32_t col = 0; col < resolution; ++col) {
                const int32_t x = origin_x + col * stride;
                const int32_t z = origin_z + row * stride;
                const size_t index = static_cast<size_t>(row) * resolution + col;
                biome_ids[index] = getBiomeAt(&generator, 4, x, 0, z);
            }
        }
        return 0;
    } catch (const std::exception&) {
        return -2;
    } catch (...) {
        return -3;
    }
}
