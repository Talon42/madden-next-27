#pragma once
#include "ModuleRegistry.h"
#include <cstdarg>

namespace Gameplay {
void StartLog(const wchar_t* executable);
void Log(const wchar_t* line);
void LogComponent(const wchar_t* component,const wchar_t* line);
void LogFormatV(const wchar_t* component,const char* format,va_list args);
void LogFormat(const wchar_t* component,const char* format,...);
void ReportInitialization(ModuleSummary summary);
void ReportStatus(const wchar_t* id,ModuleResult result);
}
