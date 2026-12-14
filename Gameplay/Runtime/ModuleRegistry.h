#pragma once
#include "Configuration.h"
#include "GameVersion.h"
#include <cstddef>

namespace Gameplay {
enum class ModuleStatus { NotRun, Unsupported, Stock, Pending, Active, Failed };

struct ModuleContext {
    unsigned char* image;
    GameVersion version;
    const Configuration& config;
    bool liveReload;
    bool startup;
};

struct ModuleResult {
    ModuleStatus status;
    const wchar_t* detail=nullptr; // optional static text owned by the rule
};

struct ModuleSummary {
    bool pending=false;
    bool failed=false;
};

struct ModuleEntry {
    const wchar_t* id;
    ModuleResult (*tick)(const ModuleContext&);
    ModuleStatus last=ModuleStatus::NotRun;
};

// Returns whether any module still needs a startup retry. The caller owns the
// retry window and the cadence; modules decide what can run outside startup.
ModuleSummary TickModules(ModuleEntry* modules,std::size_t count,const ModuleContext& context);
ModuleSummary TickRegisteredModules(const ModuleContext& context);
}
