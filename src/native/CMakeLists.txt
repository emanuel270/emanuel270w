cmake_minimum_required(VERSION 3.16)
project(bedrock_seed3d_native LANGUAGES C CXX)
cmake_policy(SET CMP0091 NEW)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

set(CUBIOMES_DIR "${CMAKE_CURRENT_SOURCE_DIR}/../../lib/cubiomes")
if(NOT EXISTS "${CUBIOMES_DIR}/finders.c")
    message(FATAL_ERROR "cubiomes-bedrock submodule is missing; initialize lib/cubiomes.")
endif()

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
set_target_properties(cubiomes_core PROPERTIES POSITION_INDEPENDENT_CODE ON)

add_library(seedfinder_native SHARED seedfinder_bridge.cpp)
target_include_directories(seedfinder_native PRIVATE "${CUBIOMES_DIR}")
target_compile_definitions(seedfinder_native PRIVATE SEEDFINDER_NATIVE_BUILD)
target_link_libraries(seedfinder_native PRIVATE cubiomes_core)
set_target_properties(seedfinder_native PROPERTIES
    PREFIX ""
    OUTPUT_NAME "libcubiomes"
    RUNTIME_OUTPUT_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/../../lib"
    LIBRARY_OUTPUT_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/../../lib"
)
foreach(configuration DEBUG RELEASE RELWITHDEBINFO MINSIZEREL)
    set_target_properties(seedfinder_native PROPERTIES
        RUNTIME_OUTPUT_DIRECTORY_${configuration} "${CMAKE_CURRENT_SOURCE_DIR}/../../lib"
        LIBRARY_OUTPUT_DIRECTORY_${configuration} "${CMAKE_CURRENT_SOURCE_DIR}/../../lib"
    )
endforeach()

if(MSVC)
    target_compile_options(cubiomes_core PRIVATE /W4 /O2 /FIlimits.h)
    target_compile_options(seedfinder_native PRIVATE /W4 /O2)
    set_property(TARGET cubiomes_core seedfinder_native PROPERTY
        MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")
else()
    target_compile_options(cubiomes_core PRIVATE -Wall -Wextra -O3 -fwrapv -include limits.h)
    target_compile_options(seedfinder_native PRIVATE -Wall -Wextra -O3)
    if(UNIX AND NOT APPLE)
        target_link_libraries(seedfinder_native PRIVATE m)
    endif()
endif()

include(CTest)
if(BUILD_TESTING)
    add_executable(seedfinder_native_smoke seedfinder_smoke.cpp)
    target_link_libraries(seedfinder_native_smoke PRIVATE seedfinder_native)
    if(WIN32)
        add_custom_command(TARGET seedfinder_native_smoke POST_BUILD
            COMMAND "${CMAKE_COMMAND}" -E copy_if_different
                "$<TARGET_FILE:seedfinder_native>"
                "$<TARGET_FILE_DIR:seedfinder_native_smoke>"
        )
    endif()
    add_test(NAME seedfinder_native_smoke COMMAND seedfinder_native_smoke)
    set_tests_properties(seedfinder_native_smoke PROPERTIES TIMEOUT 90)
endif()
