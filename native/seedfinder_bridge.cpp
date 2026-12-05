#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <exception>
#include <limits>
#include <mutex>
#include <thread>
#include <vector>

#include "seedfinder_bridge.h"

#ifdef __cplusplus
#define _Thread_local thread_local
#endif
#include "finders.h"
#undef _Thread_local

namespace {

constexpr int kMinecraftVersion = MC_1_21_60;
constexpr uint32_t kMaxBatchSize = 1'000'000;
constexpr uint32_t kMaxWorkerCount = 64;
constexpr int32_t kMaxRadiusBlocks = 4096;

struct NativeMatch {
    uint32_t offset;
    int64_t seed;
    int32_t village_x;
    int32_t village_z;
    int32_t reference_x;
    int32_t reference_z;
};

int64_t floor_div(int64_t value, int64_t divisor)
{
    int64_t quotient = value / divisor;
    const int64_t remainder = value % divisor;
    if (remainder != 0 && ((remainder < 0) != (divisor < 0)))
        --quotient;
    return quotient;
}

int64_t signed_seed(uint64_t seed)
{
    int64_t result;
    static_assert(sizeof(result) == sizeof(seed));
    std::memcpy(&result, &seed, sizeof(result));
    return result;
}

bool find_nearby_village(
    Generator* generator,
    uint64_t seed,
    const StructureConfig& config,
    int32_t radius,
    bool use_spawn,
    int32_t requested_x,
    int32_t requested_z,
    NativeMatch* match,
    uint32_t offset)
{
    Pos reference{requested_x, requested_z};
    if (use_spawn) {
        reference = estimateSpawn(generator, nullptr);
    }

    const int64_t radius_squared = static_cast<int64_t>(radius) * radius;
    const int64_t min_chunk_x = floor_div(
        static_cast<int64_t>(reference.x) - radius, 16);
    const int64_t max_chunk_x = floor_div(
        static_cast<int64_t>(reference.x) + radius, 16);
    const int64_t min_chunk_z = floor_div(
        static_cast<int64_t>(reference.z) - radius, 16);
    const int64_t max_chunk_z = floor_div(
        static_cast<int64_t>(reference.z) + radius, 16);
    const int64_t min_region_x = floor_div(min_chunk_x, config.regionSize);
    const int64_t max_region_x = floor_div(max_chunk_x, config.regionSize);
    const int64_t min_region_z = floor_div(min_chunk_z, config.regionSize);
    const int64_t max_region_z = floor_div(max_chunk_z, config.regionSize);

    bool found = false;
    int64_t nearest_distance_squared = std::numeric_limits<int64_t>::max();
    Pos nearest{};

    for (int64_t region_x = min_region_x; region_x <= max_region_x; ++region_x) {
        for (int64_t region_z = min_region_z; region_z <= max_region_z; ++region_z) {
            Pos village{};
            if (!getStructurePos(
                    Village, kMinecraftVersion, seed,
                    static_cast<int>(region_x), static_cast<int>(region_z), &village)) {
                continue;
            }

            const int64_t dx = static_cast<int64_t>(village.x) - reference.x;
            const int64_t dz = static_cast<int64_t>(village.z) - reference.z;
            const int64_t distance_squared = dx * dx + dz * dz;
            if (distance_squared > radius_squared ||
                distance_squared >= nearest_distance_squared) {
                continue;
            }
            if (!isViableStructurePos(Village, generator, village.x, village.z, 0)) {
                continue;
            }

            found = true;
            nearest_distance_squared = distance_squared;
            nearest = village;
        }
    }

    if (!found)
        return false;

    match->offset = offset;
    match->seed = signed_seed(seed);
    match->village_x = nearest.x;
    match->village_z = nearest.z;
    match->reference_x = reference.x;
    match->reference_z = reference.z;
    return true;
}

} // namespace

int32_t seedfinder_scan_villages(
    uint64_t first_seed,
    uint32_t seed_count,
    int32_t center_x,
    int32_t center_z,
    int32_t radius_blocks,
    int32_t use_spawn,
    uint32_t thread_count,
    SeedfinderVillageMatch* output,
    uint32_t output_capacity,
    uint32_t* checked)
{
    if (checked)
        *checked = 0;
    if (!checked || !output || seed_count == 0 || seed_count > kMaxBatchSize ||
        radius_blocks < 1 || radius_blocks > kMaxRadiusBlocks ||
        (use_spawn != 0 && use_spawn != 1)) {
        return -1;
    }
    if (output_capacity < seed_count)
        return -2;

    StructureConfig config{};
    if (!getStructureConfig(Village, kMinecraftVersion, &config) ||
        config.regionSize <= 0) {
        return -3;
    }

    try {
        uint32_t requested_workers = thread_count;
        if (requested_workers == 0)
            requested_workers = std::thread::hardware_concurrency();
        if (requested_workers == 0)
            requested_workers = 1;
        const uint32_t workers = std::max<uint32_t>(
            1, std::min({seed_count, requested_workers, kMaxWorkerCount}));
        std::atomic<uint32_t> next_offset{0};
        std::vector<std::vector<NativeMatch>> worker_matches(workers);
        std::vector<std::thread> threads;
        threads.reserve(workers);
        std::mutex error_mutex;
        std::exception_ptr worker_error;

        try {
            for (uint32_t worker = 0; worker < workers; ++worker) {
                threads.emplace_back([&, worker]() {
                    try {
                        Generator generator{};
                        setupGenerator(&generator, kMinecraftVersion, 0);
                        auto& matches = worker_matches[worker];
                        for (;;) {
                            const uint32_t offset = next_offset.fetch_add(1);
                            if (offset >= seed_count)
                                break;

                            const uint64_t seed = first_seed + offset;
                            applySeed(&generator, DIM_OVERWORLD, seed);
                            NativeMatch match{};
                            if (find_nearby_village(
                                    &generator, seed, config, radius_blocks,
                                    use_spawn != 0, center_x, center_z, &match, offset)) {
                                matches.push_back(match);
                            }
                        }
                    } catch (...) {
                        std::lock_guard<std::mutex> lock(error_mutex);
                        if (!worker_error)
                            worker_error = std::current_exception();
                    }
                });
            }
        } catch (...) {
            for (auto& thread : threads)
                thread.join();
            throw;
        }
        for (auto& thread : threads)
            thread.join();
        if (worker_error)
            std::rethrow_exception(worker_error);

        std::vector<NativeMatch> matches;
        for (auto& worker_matches_for_thread : worker_matches) {
            matches.insert(
                matches.end(),
                worker_matches_for_thread.begin(),
                worker_matches_for_thread.end());
        }
        std::sort(matches.begin(), matches.end(),
                  [](const NativeMatch& left, const NativeMatch& right) {
                      return left.offset < right.offset;
                  });

        for (size_t index = 0; index < matches.size(); ++index) {
            output[index] = {
                matches[index].seed,
                matches[index].village_x,
                matches[index].village_z,
                matches[index].reference_x,
                matches[index].reference_z,
            };
        }
        *checked = seed_count;
        return static_cast<int32_t>(matches.size());
    } catch (const std::exception&) {
        return -4;
    } catch (...) {
        return -5;
    }
}
