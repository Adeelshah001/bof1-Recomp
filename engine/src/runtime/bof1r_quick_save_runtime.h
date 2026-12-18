#pragma once

#include "bof1r_quick_save_policy.h"
#include "bof1r_quick_save_warning.h"
#include "gba_bus.h"
#include "mod_function_hooks.h"
#include "runtime_arm.h"

#include <string_view>

namespace bof1r::quick_save {
struct Profile {
    std::string_view rom;
    const char* hook_id;
    std::uint32_t primary, mirror, title_scan, message;
    std::uint32_t resume_primary_lr, resume_mirror_lr, write_primary_lr, shrine_mirror_lr,
                  title_lr, saved_message_lr;
    std::uint32_t owner_ram, record_ewram;
};
inline constexpr Profile kProfiles[] = {
    {"9344dcd2c815e6a5f54ead51dc45d734c3141506", "bof1r.quick-save.usa",
     0x08044370, 0x08043d8c, 0x08043aa8, 0x08068984,
     0x08040dff, 0x08040e05, 0x08043725, 0x0804372b, 0x08043ce7, 0x08066a69, 0x459c, 0x2dbd0},
    {"2c50f6a7b3bd87b7856ee6f5b643f91ca413cae0", "bof1r.quick-save.eu",
     0x0807948c, 0x0807982c, 0x080795d4, 0x080bc91c,
     0x0807475f, 0x08074765, 0x08078b6d, 0x08078b77, 0x080742a5, 0x080bb50f, 0x533c, 0x2dbd0},
    {"4ec645733cac3f83d8ae13a76b5de19f6b3d1bcf", "bof1r.quick-save.jp",
     0x08044348, 0x08043d10, 0x08043a2c, 0x08068948,
     0x08040c9f, 0x08040ca5, 0x080436a9, 0x080436af, 0x08043c6b, 0x08066a41, 0x45bc, 0x2d9d0},
};

class Runtime {
public:
    Runtime(gba::GbaBus& bus, std::span<std::uint8_t> rom_data,
            std::string_view rom, bool enabled)
      : bus_(bus), epoch_(g_runtime_state_epoch) {
        if (!enabled || current_ || !bus.save().sram_enabled() ||
            bus.save().sram_size() != kSaveSize) return;
        const auto p = std::find_if(std::begin(kProfiles), std::end(kProfiles),
            [&](const Profile& profile) { return profile.rom == rom; });
        if (p == std::end(kProfiles)) return;
        for (const auto pc : {p->primary, p->mirror, p->title_scan, p->message})
            if (!gba_mod_register_function_entry_plugin(p->hook_id, pc, 1, hook))
                return;
        if (!set_warning(rom_data,static_cast<unsigned>(p-std::begin(kProfiles)))) return;
        if (!gba_mod_set_function_hook_enabled(p->hook_id, 1)) return;
        profile_ = p;
        current_ = this;
    }
    ~Runtime() {
        if (profile_) {
            gba_mod_set_function_hook_enabled(profile_->hook_id, 0);
            current_ = nullptr;
        }
    }
    Runtime(const Runtime&) = delete;
    Runtime& operator=(const Runtime&) = delete;
    bool enabled() const { return profile_ != nullptr; }

    bool stage(std::vector<std::uint8_t>& outgoing) {
        check_epoch();
        return policy_.stage(outgoing);
    }
    bool pending() {
        check_epoch();
        return policy_.pending();
    }
    bool matches_disk(std::span<const std::uint8_t> saved) const {
        return policy_.matches_disk(saved);
    }
    void finish(bool committed) { policy_.finish_attempt(committed); }

private:
    void check_epoch() {
        if (epoch_ == g_runtime_state_epoch) return;
        epoch_ = g_runtime_state_epoch;
        policy_.reset();
    }

    static int hook(std::uint32_t pc, int thumb, ArmCpuState* cpu) {
        if (!current_ || !thumb || !cpu) return 0;
        auto& h = *current_;
        const auto& p = *h.profile_;
        const auto lr = cpu->R[14];
        h.check_epoch();
        if (pc == p.title_scan && lr == p.title_lr) {
            h.policy_.reset();
            return 0;
        }
        const auto slot = h.bus_.iwram_ptr()[p.owner_ram];
        if (pc == p.primary && lr == p.write_primary_lr && cpu->R[0] == 3) {
            h.policy_.reset();
            return 0;
        }
        if (pc == p.message && lr == p.saved_message_lr) {
            // The native success message comes after the full Quick Save write.
            h.policy_.identify(h.bus_.save().sram_bytes(),slot);
            return 0;
        }
        if (pc == p.mirror && lr == p.shrine_mirror_lr) {
            // Same serializer handles mode 0 regular and mode 1 Quick Save.
            if (cpu->R[0] == slot && slot < 3)
                h.policy_.observe_shrine(h.bus_.save().sram_bytes(),slot,
                    {h.bus_.ewram_ptr()+p.record_ewram,kRecordSize});
            return 0;
        }
        if (cpu->R[0] != 3) return 0;
        if (pc == p.mirror && lr == p.resume_mirror_lr) {
            // The original title path has accepted its own Quick Save. The
            // durable owner is restored to IWRAM later, not at these writes.
            // Even an accepted degraded mirror must never be consumed;
            // automatic shrine supersession receives the stricter receipt.
            const auto bytes = h.bus_.save().sram_bytes();
            if (bytes.size() == kSaveSize)
                h.policy_.identify(bytes,bytes[kOwner]);
        } else if (pc != p.primary || lr != p.resume_primary_lr) {
            return 0;
        }
        // Directly compiled BL has a host return marker; the instruction-level
        // interpreter may not. Match the top marker only, never an outer ISR.
        const auto ret = lr & ~1u;
        const auto depth = runtime_call_stack_depth();
        if (depth > runtime_call_stack_floor() && runtime_call_stack_data()[depth-1] == ret)
            (void)runtime_call_should_return(ret);
        cpu->R[15] = ret;
        return 1;
    }

    gba::GbaBus& bus_;
    unsigned long long epoch_;
    const Profile* profile_ = nullptr;
    Session policy_;
    static inline Runtime* current_ = nullptr;
};
} // namespace bof1r::quick_save
