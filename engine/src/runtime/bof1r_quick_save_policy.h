#pragma once

#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <optional>
#include <span>
#include <vector>

namespace bof1r::quick_save {
constexpr std::size_t kSaveSize = 0x8000, kRecordSize = 0x500;
constexpr std::size_t kQuick = 6 * kRecordSize, kAuxEnd = 0x7a00, kOwner = 0x447a;
constexpr std::array<std::uint8_t, 6> kMagic{'C', 'A', 'P', 'C', 'O', 'M'};

inline bool valid_record(std::span<const std::uint8_t> record) {
    if (record.size() != kRecordSize ||
        !std::equal(kMagic.begin(), kMagic.end(), record.begin() + 0x29e))
        return false;
    unsigned sum = 0;
    for (std::size_t i = 2; i <= 0x4fa; ++i) sum += record[i];
    return static_cast<std::uint16_t>(sum) ==
           (unsigned(record[0]) | (unsigned(record[1]) << 8));
}

inline bool valid_pair(std::span<const std::uint8_t> records) {
    if (records.size() != 2*kRecordSize) return false;
    const auto first = records.first(kRecordSize);
    const auto second = records.last(kRecordSize);
    return valid_record(first) && valid_record(second) &&
           std::equal(first.begin(), first.end(), second.begin());
}

class Session {
public:
    void reset() {
        receipt_.clear();
        shrine_.reset();
    }

    // Call only when the original guest has resumed or completed this exact checkpoint.
    bool identify(std::span<const std::uint8_t> sram, unsigned slot) {
        reset();
        if (sram.size() != kSaveSize || slot >= 3 || sram[kOwner] != slot ||
            !valid_pair(sram.subspan(kQuick, 2*kRecordSize))) return false;
        receipt_.assign(sram.begin() + kQuick, sram.begin() + kAuxEnd);
        return true;
    }

    // Call only for the normal serializer at its authenticated mirror writer.
    void observe_shrine(std::span<const std::uint8_t> sram, unsigned slot,
                        std::span<const std::uint8_t> record) {
        shrine_.reset();
        if (slot >= 3 || !same_checkpoint(sram) || sram[kOwner] != slot ||
            !valid_record(record)) return;
        shrine_.emplace();
        shrine_->begin = 2*kRecordSize*slot;
        std::copy(record.begin(), record.end(), shrine_->record.begin());
    }

    // Always stage a full-size copy; never give this routine the live SRAM span.
    // On failure the caller keeps its unmodified SRAM and drops the pending retirement.
    bool stage(std::vector<std::uint8_t>& outgoing) const {
        if (!shrine_ || !same_checkpoint(outgoing)) return false;
        const auto pair = std::span(outgoing).subspan(shrine_->begin, 2*kRecordSize);
        if (!valid_pair(pair) ||
            !std::equal(shrine_->record.begin(), shrine_->record.end(), pair.begin()))
            return false;
        std::fill_n(outgoing.begin() + kQuick, 2*kRecordSize, 0);
        return true;
    }

    bool pending() const { return shrine_.has_value(); }
    bool matches_disk(std::span<const std::uint8_t> saved) const {return same_checkpoint(saved);}

    void finish_attempt(bool committed) {
        shrine_.reset();
        if (committed) receipt_.clear();
    }

private:
    bool same_checkpoint(std::span<const std::uint8_t> sram) const {
        return !receipt_.empty() && sram.size() == kSaveSize &&
               std::equal(receipt_.begin(), receipt_.end(), sram.begin() + kQuick);
    }

    struct ShrineWrite {
        std::size_t begin;
        std::array<std::uint8_t,kRecordSize> record;
    };
    std::vector<std::uint8_t> receipt_;
    std::optional<ShrineWrite> shrine_;
};
} // namespace bof1r::quick_save
