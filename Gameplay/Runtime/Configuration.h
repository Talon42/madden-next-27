#pragma once
#include <windows.h>

namespace Gameplay {
class Configuration {
public:
    bool OpenBeside(const wchar_t* executable);
    bool IsValue(const wchar_t* section, const wchar_t* key, const wchar_t* value) const;
    bool LiveReload() const;
private:
    wchar_t path_[MAX_PATH]{};
};
}
