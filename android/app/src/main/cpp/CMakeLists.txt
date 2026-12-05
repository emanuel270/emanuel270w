cmake_minimum_required(VERSION 3.22.1)
project(bedrockseed2d_android LANGUAGES C CXX)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

get_filename_component(REPO_ROOT "${CMAKE_CURRENT_LIST_DIR}/../../../../.." ABSOLUTE)
set(CUBIOMES_DIR "${REPO_ROOT}/lib/cubiomes")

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
    "${CUBIOMES_DIR}/cave.c"
)
target_include_directories(cubiomes_core PUBLIC "${CUBIOMES_DIR}")
target_compile_options(cubiomes_core PRIVATE -O3 -fwrapv -include limits.h)

add_library(seedfinder_native SHARED
    "${REPO_ROOT}/src/native/seedfinder_bridge.cpp"
)
target_include_directories(seedfinder_native PRIVATE
    "${CUBIOMES_DIR}"
    "${REPO_ROOT}/src/native"
)
target_compile_definitions(seedfinder_native PRIVATE SEEDFINDER_NATIVE_BUILD)
target_compile_options(seedfinder_native PRIVATE -O3)
target_link_options(seedfinder_native PRIVATE "-Wl,-z,max-page-size=16384")
target_link_libraries(seedfinder_native PRIVATE cubiomes_core m)

add_library(seedfinder_android SHARED android_jni.cpp)
target_include_directories(seedfinder_android PRIVATE "${REPO_ROOT}/src/native")
target_link_options(seedfinder_android PRIVATE "-Wl,-z,max-page-size=16384")
target_link_libraries(seedfinder_android PRIVATE seedfinder_native log)
