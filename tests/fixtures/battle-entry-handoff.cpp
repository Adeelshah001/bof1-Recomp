#include "../../src/battle_entry.h"

using bof1r::battle_view::EntryTransition;

constexpr bool verify_handoff() {
    EntryTransition entry;
    return !entry.observe(1, false, false, true) // title/field/ordinary blank
        && entry.observe(1, true, false, true)   // initial field fade
        && entry.observe(1, true, false, true)   // no ground: extend backdrop
        && !entry.observe(1, true, true, true)   // arena owns the margins
        && !entry.observe(1, true, false, true)  // later battle flash/exit
        && !entry.observe(1, false, false, true)
        && !entry.observe(1, true, false, false) // stock width
        && !entry.observe(1, true, true, false)  // arena arrived at stock width
        && !entry.observe(1, true, false, true)  // live toggle does not restart
        && entry.observe(2, true, false, true)   // restored before first arena
        && !entry.observe(3, true, true, true)   // restored after first arena
        && !entry.observe(3, true, false, true);
}

static_assert(verify_handoff());

int main() {}
