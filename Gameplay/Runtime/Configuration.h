#pragma once
#include <windows.h>

namespace Gameplay {
class Configuration {
public:
    bool IsValue(const wchar_t* section,const wchar_t* key,const wchar_t* value) const;
    bool LiveReload() const;
};
}
