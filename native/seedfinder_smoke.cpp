#include <cstdint>
#include <iostream>

#include "seedfinder_bridge.h"

int main()
{
    SeedfinderVillageMatch result[1]{};
    uint32_t checked = 0;
    const int32_t matches = seedfinder_scan_villages(
        6666, 1, 0, 0, 300, 0, 1, result, 1, &checked);
    if (matches != 1 || checked != 1 ||
        result[0].seed != 6666 ||
        result[0].village_x != -168 ||
        result[0].village_z != 56) {
        std::cerr << "Native scan failed: result=" << matches
                  << ", checked=" << checked << '\n';
        return 1;
    }
    std::cout << "seed=" << result[0].seed
              << " village=(" << result[0].village_x
              << ',' << result[0].village_z << ")\n";
    return 0;
}
