if(NOT EXISTS "${UPSTREAM_CMAKE}")
    message(FATAL_ERROR "cubiomes-bedrock CMakeLists.txt was not found: ${UPSTREAM_CMAKE}")
endif()

file(READ "${UPSTREAM_CMAKE}" upstream_cmake)
set(upstream_flags [=[set(CMAKE_C_FLAGS "${CMAKE_C_FLAGS} -Wall -Wextra")]=])
set(portable_flags [=[
if(MSVC)
    set(CMAKE_C_FLAGS "${CMAKE_C_FLAGS} /W4")
else()
    set(CMAKE_C_FLAGS "${CMAKE_C_FLAGS} -Wall -Wextra")
endif()]=])

string(FIND "${upstream_cmake}" "${upstream_flags}" flags_position)
if(flags_position EQUAL -1)
    message(FATAL_ERROR "Pinned cubiomes-bedrock compiler flags changed; update the compatibility patch.")
endif()

string(REPLACE "${upstream_flags}" "${portable_flags}" upstream_cmake "${upstream_cmake}")
file(WRITE "${UPSTREAM_CMAKE}" "${upstream_cmake}")
