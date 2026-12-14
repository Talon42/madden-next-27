#pragma once
#include "ModuleRegistry.h"

namespace Gameplay {
void StartLog(const wchar_t* executable);
void Log(const wchar_t* line);
void ReportInitialization(ModuleSummary summary);
void ReportStatus(const wchar_t* id,ModuleResult result);
}
