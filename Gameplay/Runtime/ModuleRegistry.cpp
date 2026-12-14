#include "ModuleRegistry.h"
#include "Diagnostics.h"

namespace Kickoff { Gameplay::ModuleResult Tick(const Gameplay::ModuleContext&); }
namespace Touchbacks { Gameplay::ModuleResult Tick(const Gameplay::ModuleContext&); }
namespace Overtime { Gameplay::ModuleResult Tick(const Gameplay::ModuleContext&); }

Gameplay::ModuleSummary Gameplay::TickModules(ModuleEntry* modules,std::size_t count,const ModuleContext& context) {
    ModuleSummary summary;
    for (std::size_t i=0;i<count;++i) {
        auto& module=modules[i];
        if (context.liveReload || module.last==ModuleStatus::NotRun || module.last==ModuleStatus::Pending) {
            const auto result=module.tick(context);
            if (result.status!=module.last) ReportStatus(module.id,result);
            module.last=result.status;
        }
        summary.pending |= module.last==ModuleStatus::Pending;
        summary.failed |= module.last==ModuleStatus::Failed || module.last==ModuleStatus::Unsupported;
    }
    return summary;
}

Gameplay::ModuleSummary Gameplay::TickRegisteredModules(const ModuleContext& context) {
    // Explicit registration avoids static constructors and makes order visible.
    static ModuleEntry modules[]={
        {L"kickoff-touchback",Touchbacks::Tick},
        {L"kickoff-tee",Kickoff::Tick},
        {L"overtime",Overtime::Tick},
    };
    return TickModules(modules,_countof(modules),context);
}
