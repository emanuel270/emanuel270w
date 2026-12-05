#include <cstdint>
#include <iostream>
#include <vector>

#include "seedfinder_bridge.h"

int main()
{
    SeedfinderMatch result[1]{};
    uint32_t checked = 0;
    const int32_t village_id = 5;
    const int32_t matches = seedfinder_scan(
        6666, 1, "1.21.60", 0, 0, 300, 64, nullptr, 0, &village_id, 1,
        result, 1, &checked);
    if (matches != 1 || checked != 1 ||
        result[0].seed != 6666 || result[0].structure_id != village_id ||
        result[0].structure_x != -168 || result[0].structure_z != 56) {
        std::cerr << "Native structure scan failed: result=" << matches
                  << ", checked=" << checked << '\n';
        return 1;
    }

    const int32_t outside_matches = seedfinder_scan(
        6666, 1, "1.21.60", 0, 0, 100, 64, nullptr, 0, &village_id, 1,
        result, 1, &checked);
    if (outside_matches != 0 || checked != 1) {
        std::cerr << "Native structure radius filter failed\n";
        return 1;
    }

    const int32_t selected_structures[] = {village_id, 11};
    SeedfinderMatch structure_results[2]{};
    const int32_t structure_matches = seedfinder_scan(
        6666, 1, "1.21.60", 0, 0, 4096, 64, nullptr, 0, selected_structures, 2,
        structure_results, 2, &checked);
    if (structure_matches != 2 || checked != 1 ||
        structure_results[0].structure_id != village_id ||
        structure_results[1].structure_id != selected_structures[1]) {
        std::cerr << "Native multi-structure results failed\n";
        return 1;
    }

    constexpr int resolution = 16;
    std::vector<int32_t> biomes(resolution * resolution);
    if (seedfinder_generate_biome_map(
            6666, "1.21.60", 0, 0, 300, resolution, biomes.data()) != 0) {
        std::cerr << "Native biome map generation failed\n";
        return 1;
    }
    for (const int32_t biome : biomes) {
        if (biome < 0) {
            std::cerr << "Native biome map contains invalid data\n";
            return 1;
        }
    }
    std::cout << "seed=" << result[0].seed
              << " village=(" << result[0].structure_x
              << ',' << result[0].structure_z << ")\n";
    return 0;
}
