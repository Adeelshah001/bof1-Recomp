#pragma once
#include <filesystem>
bool prepare_usa_native(const std::filesystem::path& rom, const std::filesystem::path& config,
                        const std::filesystem::path& digest_table, const std::filesystem::path& cache);
// Optional progress for the launcher window: percent of module groups
// done, and whether any group had to compile (first launch) vs load
// from the verified cache. Pass nullptr to clear.
void set_native_progress(void (*callback)(int percent, bool compiling));
