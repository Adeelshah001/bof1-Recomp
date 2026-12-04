cmake_minimum_required(VERSION 3.20)
project(BOF1R LANGUAGES C CXX)

if(NOT DEFINED GBARECOMP_ROOT)
    set(GBARECOMP_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/LocalBuild/gbarecomp")
endif()
set(BOF1R_RECOMP_OUTPUT "${CMAKE_CURRENT_SOURCE_DIR}/LocalBuild/BOF1R_Recomp" CACHE PATH "Local game translation")
set(BOF1R_OMNI_REGION "usa" CACHE STRING "Game region: usa, eu, jp")
if(NOT BOF1R_OMNI_REGION MATCHES "^(usa|eu|jp)$")
    message(FATAL_ERROR "Unsupported BOF1R region: ${BOF1R_OMNI_REGION}")
endif()
set(RECOMP_OUTPUT "${BOF1R_RECOMP_OUTPUT}")
set(GBARECOMP_RUNTIME_UI_ROOT "" CACHE PATH "Optional recomp-ui source for the in-game Recomp Menu")
set(GBARECOMP_GENERATED_BIOS_DIR "${RECOMP_OUTPUT}/bios" CACHE PATH "Local BIOS translation")
if(WIN32)
    set(SDL2_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/LocalBuild/SDL2-2.32.10")
    set(SDL2_INCLUDE_DIR "${SDL2_ROOT}/include" CACHE PATH "SDL2 headers")
    set(SDL2_LIBRARY "${SDL2_ROOT}/lib/x64/SDL2.lib" CACHE FILEPATH "SDL2 x64 import library")
else()
    find_path(SDL2_INCLUDE_DIR SDL.h PATH_SUFFIXES SDL2 REQUIRED)
    find_library(SDL2_LIBRARY NAMES SDL2 REQUIRED)
endif()

if(NOT EXISTS "${GBARECOMP_ROOT}/CMakeLists.txt"
   OR NOT EXISTS "${RECOMP_OUTPUT}/generated/dispatch_table.cpp"
   OR NOT EXISTS "${GBARECOMP_GENERATED_BIOS_DIR}/bios_recompiled.cpp"
   OR NOT EXISTS "${SDL2_LIBRARY}")
    message(FATAL_ERROR "Run the platform setup launcher to prepare the runtime, game, and BIOS.")
endif()

add_subdirectory("${GBARECOMP_ROOT}" gbarecomp_build EXCLUDE_FROM_ALL)

file(GLOB game_sources CONFIGURE_DEPENDS "${RECOMP_OUTPUT}/generated/*.cpp")
add_library(gbarecomp_game STATIC ${game_sources})
target_compile_features(gbarecomp_game PRIVATE cxx_std_20)
target_include_directories(gbarecomp_game PRIVATE
    "${GBARECOMP_ROOT}/src/armv4t" "${GBARECOMP_ROOT}/src/gba")
if(MSVC)
    target_compile_options(gbarecomp_game PRIVATE /O2 /bigobj)
elseif(WIN32 AND CMAKE_CXX_COMPILER_ID STREQUAL "GNU")
    # Avoid heavy optimization on ROM-generated code, but guest tail transfers must remain jumps.
    target_compile_options(gbarecomp_game PRIVATE "$<$<CONFIG:Release>:-O1;-foptimize-sibling-calls>")
endif()

# A packaged build supplies its verified Python. Keep ordinary developer builds unchanged.
# A changed generator may compile successfully with subtly different behavior.
set(BOF1R_COMPACT_GUEST_PYTHON "" CACHE FILEPATH "Python for optional generated instruction factoring")
if(BOF1R_COMPACT_GUEST_PYTHON AND
   NOT "$ENV{BOF1R_ORIGINAL_GUEST}" STREQUAL "1" AND
   CMAKE_CXX_COMPILER_ID MATCHES "^(GNU|Clang|AppleClang)$" AND
   CMAKE_BUILD_TYPE STREQUAL "Release")
    set(guest_wrapper "${CMAKE_CURRENT_SOURCE_DIR}/scripts/compile-guest.py")
    set(pin_args --pinned-emitter "${GBARECOMP_ROOT}")
    # VerifyGlobs.cmake serializes these as quoted CMake literals. Normalize native
    # Win32 backslashes first; otherwise paths such as C:\temp acquire escape sequences.
    file(TO_CMAKE_PATH "${GBARECOMP_ROOT}" emitter_root)
    file(GLOB pinned_emitter_files CONFIGURE_DEPENDS
        "${emitter_root}/src/recompile/*.h" "${emitter_root}/src/recompile/*.cpp"
        "${emitter_root}/src/armv4t/*.h" "${emitter_root}/src/armv4t/*.cpp"
        "${emitter_root}/external/arm-recomp-core/profiles/armv4t_gba/*.h"
        "${emitter_root}/external/arm-recomp-core/profiles/armv4t_gba/*.cpp")
    if(WIN32)
        set(receipt "${RECOMP_OUTPUT}/.generated-bof1r-cache.json")
        list(APPEND pin_args "${receipt}")
        if(EXISTS "${receipt}")
            list(APPEND pinned_emitter_files "${receipt}")
        endif()
    endif()
    set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${guest_wrapper}" ${pinned_emitter_files})
    execute_process(COMMAND "${BOF1R_COMPACT_GUEST_PYTHON}" "${guest_wrapper}" ${pin_args}
        RESULT_VARIABLE known_emitter)
    if(known_emitter STREQUAL "0")
        message(STATUS "Compacting generated guest code with the verified release emitter")
        if(NOT (WIN32 AND CMAKE_CXX_COMPILER_ID STREQUAL "GNU"))
            target_compile_options(gbarecomp_game PRIVATE "$<$<CONFIG:Release>:-O1;-foptimize-sibling-calls>")
        endif()
        set_property(TARGET gbarecomp_game PROPERTY CXX_COMPILER_LAUNCHER
            "${BOF1R_COMPACT_GUEST_PYTHON};${guest_wrapper}")
        set_source_files_properties(${game_sources} PROPERTIES OBJECT_DEPENDS "${guest_wrapper}")
    else()
        message(WARNING "Unrecognized guest code generator; compiling its original output without factoring")
    endif()
elseif(BOF1R_COMPACT_GUEST_PYTHON)
    message(STATUS "Compiling original generated guest code (opt-out or unsupported configuration)")
endif()

if(WIN32)
    add_executable(BOF1R WIN32 src/main.cpp)
    if(EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/icon.ico")
        target_sources(BOF1R PRIVATE resources.rc)
    endif()
else()
    add_executable(BOF1R src/main.cpp)
    set_target_properties(BOF1R PROPERTIES SUFFIX ".exe")
endif()
if(MSVC)
    target_link_options(BOF1R PRIVATE /ENTRY:mainCRTStartup)
endif()
target_compile_features(BOF1R PRIVATE cxx_std_20)
target_include_directories(BOF1R PRIVATE "${GBARECOMP_ROOT}/src/gba")
if(BOF1R_OMNI_REGION STREQUAL "eu")
    target_compile_definitions(BOF1R PRIVATE BOF1R_REGIONAL_PROFILE=1)
elseif(BOF1R_OMNI_REGION STREQUAL "jp")
    target_compile_definitions(BOF1R PRIVATE BOF1R_REGIONAL_PROFILE=2)
endif()
target_link_gbarecomp_runtime_stack(BOF1R gbarecomp_game)
if(WIN32)
    # WinHTTP backs the self-update check in src/update_check.h.
    target_link_libraries(BOF1R PRIVATE winhttp)
endif()
if(GBARECOMP_RUNTIME_UI_ROOT)
    include("${GBARECOMP_RUNTIME_UI_ROOT}/recomp_ui.cmake")
    recomp_target_launcher_ui(BOF1R CONSOLE gba)
endif()
if(WIN32)
    add_custom_command(TARGET BOF1R POST_BUILD
        COMMAND "${CMAKE_COMMAND}" -E copy_if_different
            "${SDL2_ROOT}/lib/x64/SDL2.dll" "$<TARGET_FILE_DIR:BOF1R>/SDL2.dll"
        VERBATIM)
endif()
