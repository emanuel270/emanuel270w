cmake_minimum_required(VERSION 3.16)
project(seedfinder_native LANGUAGES C CXX)

if(MSVC)
    cmake_policy(SET CMP0091 NEW)
    set(CMAKE_MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")
endif()

include(FetchContent)

# The pinned upstream project still declares CMake 2.8, rejected by CMake 4.
set(CMAKE_POLICY_VERSION_MINIMUM 3.5)

FetchContent_Declare(
    cubiomes_bedrock
    GIT_REPOSITORY https://github.com/FragrantResult186/cubiomes-bedrock.git
    GIT_TAG b790b76f54fdd3afd1cb99674eb3fea1923a1bd7
    GIT_SHALLOW TRUE
    PATCH_COMMAND
        "${CMAKE_COMMAND}"
        "-DUPSTREAM_CMAKE=<SOURCE_DIR>/CMakeLists.txt"
        -P "${CMAKE_CURRENT_LIST_DIR}/patch_cubiomes_cmake.cmake"
)
FetchContent_MakeAvailable(cubiomes_bedrock)

# This pinned upstream revision uses INT_MIN without including limits.h.
target_compile_features(objects PRIVATE c_std_11)
if(MSVC)
    target_compile_options(objects PRIVATE /FIlimits.h)
else()
    target_compile_options(objects PRIVATE -include limits.h)
endif()
# Its CMake source list also omits cave.c, which its Makefile includes.
target_sources(objects PRIVATE "${cubiomes_bedrock_SOURCE_DIR}/cave.c")

find_package(Threads REQUIRED)

add_library(seedfinder_native SHARED seedfinder_bridge.cpp)
target_compile_features(seedfinder_native PRIVATE cxx_std_17)
target_compile_definitions(seedfinder_native PRIVATE SEEDFINDER_NATIVE_BUILD)
target_include_directories(seedfinder_native PRIVATE "${cubiomes_bedrock_SOURCE_DIR}")
target_include_directories(seedfinder_native PUBLIC "${CMAKE_CURRENT_SOURCE_DIR}")
target_link_libraries(seedfinder_native PRIVATE cubiomes_static Threads::Threads)
if(UNIX AND NOT APPLE)
    target_link_libraries(seedfinder_native PRIVATE m)
endif()

set_target_properties(seedfinder_native PROPERTIES
    OUTPUT_NAME seedfinder_native
    RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin"
    LIBRARY_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin"
    ARCHIVE_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/lib"
)
foreach(configuration DEBUG RELEASE RELWITHDEBINFO MINSIZEREL)
    set_target_properties(seedfinder_native PROPERTIES
        RUNTIME_OUTPUT_DIRECTORY_${configuration} "${CMAKE_BINARY_DIR}/bin"
        LIBRARY_OUTPUT_DIRECTORY_${configuration} "${CMAKE_BINARY_DIR}/bin"
        ARCHIVE_OUTPUT_DIRECTORY_${configuration} "${CMAKE_BINARY_DIR}/lib"
    )
endforeach()

if(MSVC)
    target_compile_options(seedfinder_native PRIVATE /O2)
else()
    target_compile_options(seedfinder_native PRIVATE -O3)
endif()

include(CTest)
if(BUILD_TESTING)
    add_executable(seedfinder_native_smoke seedfinder_smoke.cpp)
    target_compile_features(seedfinder_native_smoke PRIVATE cxx_std_17)
    target_link_libraries(seedfinder_native_smoke PRIVATE seedfinder_native)
    add_test(NAME seedfinder_native_smoke COMMAND seedfinder_native_smoke)
endif()
