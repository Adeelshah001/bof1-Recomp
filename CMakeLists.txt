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

# Portable builds use the same pinned header as the CLI build.
if(EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/preparation/gbarecomp/CMakeLists.txt")
    set(GBARECOMP_TOMLPP_INCLUDE_DIR "${CMAKE_CURRENT_SOURCE_DIR}/preparation/tomlplusplus")
    if(NOT EXISTS "${GBARECOMP_TOMLPP_INCLUDE_DIR}/toml.hpp")
        message(FATAL_ERROR "Packaged toml.hpp is missing. Extract the complete release ZIP.")
    endif()
endif()
add_subdirectory("${GBARECOMP_ROOT}" gbarecomp_build EXCLUDE_FROM_ALL)

if(TARGET gbarecomp_runtime AND EXISTS "${GBARECOMP_ROOT}/src/runtime/bof1r_quick_save_runtime.h")
    # Verify exact capability rather than assuming that a reused build has the hook.
    set(qs_region "${BOF1R_OMNI_REGION}")
    if(qs_region STREQUAL "usa")
        set(profile 0)
        set(required 08044370 08043D8C 08043AA8 08068984)
    elseif(qs_region STREQUAL "eu")
        set(profile 1)
        set(required 0807948C 0807982C 080795D4 080BC91C)
    elseif(qs_region STREQUAL "jp")
        set(profile 2)
        set(required 08044348 08043D10 08043A2C 08068948)
    else()
        message(FATAL_ERROR "Not a Quick Save profile")
    endif()
    file(GLOB parts CONFIGURE_DEPENDS "${RECOMP_OUTPUT}/generated/recompiled_[0-9][0-9][0-9].cpp")
    set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS ${parts})
    foreach(part IN LISTS parts)
        file(READ "${part}" generated)
        foreach(pc IN LISTS required)
            string(FIND "${generated}" "if (gba_mod_function_entry(0x${pc}u, 1u, &g_cpu)) return;" hit)
            if(NOT hit EQUAL -1)
                list(REMOVE_ITEM required "${pc}")
            endif()
        endforeach()
        if(NOT required)
            break()
        endif()
    endforeach()
    if(required)
        message(STATUS "Stock Quick Save fallback: missing compiled hooks ${required}")
    else()
        target_compile_definitions(gbarecomp_runtime PRIVATE BOF1R_VERIFIED_QUICK_SAVE_PROFILE=${profile})
        message(STATUS "Verified exact ${qs_region} native Quick Save hook capability")
    endif()
endif()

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
    # Packaged MinGW windres cannot invoke its preprocessor from an install path
    # containing spaces. Link the same COFF resource used by the launcher.
    set(packaged_icon "${CMAKE_CURRENT_SOURCE_DIR}/preparation/bof1r-icon.o")
    if(MINGW AND EXISTS "${packaged_icon}")
        add_executable(BOF1R WIN32 src/main.cpp "${packaged_icon}")
    else()
        add_executable(BOF1R WIN32 src/main.cpp resources.rc)
        set_property(SOURCE resources.rc APPEND PROPERTY OBJECT_DEPENDS "${CMAKE_CURRENT_SOURCE_DIR}/icon.ico")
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
