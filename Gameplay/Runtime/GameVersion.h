#pragma once

namespace Gameplay {
enum class GameVersion { Unknown, UsPatch6 };
bool IsGameExecutable(const wchar_t* executable);
GameVersion DetectGameVersion(const wchar_t* executable);
#ifdef MADDEN_FINANCE_CANDIDATE
bool HasFinanceTemplate();
#endif
}
