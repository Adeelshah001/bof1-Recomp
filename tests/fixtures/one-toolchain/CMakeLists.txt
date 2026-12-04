cmake_minimum_required(VERSION 3.20)
project(BOF1RWindowsToolchainFixture LANGUAGES C CXX)
add_subdirectory("${GBARECOMP_ROOT}" engine EXCLUDE_FROM_ALL)
add_executable(one-toolchain-probe probe.cpp
    "${GBARECOMP_ROOT}/src/runtime/overlay_compile.cpp"
    "${GBARECOMP_ROOT}/src/runtime/overlay_emit.cpp"
    "${GBARECOMP_ROOT}/src/gba/crc32.cpp")
target_compile_features(one-toolchain-probe PRIVATE cxx_std_20)
if(BOF1R_PROBE_BAKED_HEADERS)
    target_compile_definitions(one-toolchain-probe PRIVATE GBARECOMP_SRC_DIR="${GBARECOMP_ROOT}")
endif()
target_include_directories(one-toolchain-probe PRIVATE
    "${CMAKE_CURRENT_BINARY_DIR}" "${GBARECOMP_ROOT}/src/runtime")
target_link_libraries(one-toolchain-probe PRIVATE gbarecomp_recompile_core)
target_link_options(one-toolchain-probe PRIVATE -municode)
