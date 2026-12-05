cmake_minimum_required(VERSION 3.22)
project(bedrockseed2d_unity LANGUAGES C CXX)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)

get_filename_component(REPOSITORY_ROOT "${CMAKE_CURRENT_LIST_DIR}/../.." ABSOLUTE)
set(CUBIOMES_DIR "${REPOSITORY_ROOT}/lib/cubiomes")
set(PLUGIN_OUTPUT_DIR
    "${REPOSITORY_ROOT}/unity/Assets/Plugins/Android/${ANDROID_ABI}")

add_library(cubiomes_core STATIC
    "${CUBIOMES_DIR}/finders.c"
    "${CUBIOMES_DIR}/jigsaw.c"
    "${CUBIOMES_DIR}/generator.c"
    "${CUBIOMES_DIR}/layers.c"
    "${CUBIOMES_DIR}/biomenoise.c"
    "${CUBIOMES_DIR}/biomes.c"
    "${CUBIOMES_DIR}/noise.c"
    "${CUBIOMES_DIR}/util.c"
    "${CUBIOMES_DIR}/quadbase.c"
    "${CUBIOMES_DIR}/mt.c"
    "${CUBIOMES_DIR}/cave.c")
target_include_directories(cubiomes_core PUBLIC "${CUBIOMES_DIR}")
target_compile_options(cubiomes_core PRIVATE -O3 -fwrapv -include limits.h)

add_library(seedfinder_unity SHARED
    "${REPOSITORY_ROOT}/src/native/seedfinder_bridge.cpp")
target_include_directories(seedfinder_unity PRIVATE "${CUBIOMES_DIR}")
target_compile_definitions(seedfinder_unity PRIVATE SEEDFINDER_NATIVE_BUILD)
target_compile_options(seedfinder_unity PRIVATE -O3)
target_link_libraries(seedfinder_unity PRIVATE cubiomes_core m)
set_target_properties(seedfinder_unity PROPERTIES
    OUTPUT_NAME "seedfinder_unity"
    LIBRARY_OUTPUT_DIRECTORY "${PLUGIN_OUTPUT_DIR}")
